import math
import torch
from projection import project

def normalize(p):
    center=p.mean(dim=0)
    radius=torch.linalg.vector_norm(p-center,dim=1).mean()
    if float(radius.detach())<1e-10:
        raise ValueError('coincident points')
    scale=math.sqrt(2)/radius
    return (p-center)*scale,center,scale

def center_projection(p,q,w,solver='eigh'):
    if any(t.device.type!='cpu' or t.dtype!=torch.float64 for t in (p,q,w)):
        raise ValueError('CPU float64 inputs required')
    if p.ndim!=2 or p.shape[1]!=2 or q.shape!=p.shape or w.shape!=(len(p),):
        raise ValueError('unpaired observations')
    if not all(bool(torch.isfinite(t).all()) for t in (p,q,w)) or bool((w<0).any()) or int((w>0).sum())<4:
        raise ValueError('invalid observations or weights')
    a,mean,scale=normalize(p)
    b,offset,restore=normalize(q)
    ones=torch.ones_like(w)
    x=torch.cat([a,ones[:,None]],1)
    zero=torch.zeros_like(x)
    rows=torch.stack([torch.cat([x,zero,-b[:,:1]*x],1),torch.cat([zero,x,-b[:,1:]*x],1)],1)
    design=(torch.sqrt(w/w.mean())[:,None,None]*rows).reshape(-1,9)
    if solver=='svd':
        if len(p)==4:
            design=torch.cat([design,torch.zeros_like(design[:1])])
        _,s,vh=torch.linalg.svd(design,full_matrices=False)
        if float((s[-2]**2-s[-1]**2).detach())<=float(s[0].detach())**2*1e-11:
            raise ValueError('nonunique nullspace')
        h=vh[-1]
    else:
        eig,v=torch.linalg.eigh(design.T@design)
        if float((eig[1]-eig[0]).detach())<=float(eig[-1].detach())*1e-11:
            raise ValueError('nonunique nullspace')
        h=v[:,0]
    center=torch.cat([(128.-mean)*scale,ones[:1]])
    return (project(h.reshape(3,3),center)/restore+offset)/4
