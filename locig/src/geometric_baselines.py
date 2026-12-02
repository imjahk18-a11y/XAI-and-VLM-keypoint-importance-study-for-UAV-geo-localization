import numpy as np
import torch
from scipy.spatial import cKDTree
from scipy.stats import rankdata
from torch_dlt import center_projection

def rank(x):
    return (rankdata(x)-.5)/len(x)

def spatial(p,q):
    k=min(4,len(p))
    return sum(cKDTree(x/s).query(x/s,k=k)[0][:,1:].mean(1) for x,s in [(p,256),(q,512)])/2

def coordinate_jac(p,q):
    a,b=[torch.from_numpy(np.asarray(z,dtype=np.float64)) for z in (p,q)]
    ones=torch.ones(len(p),dtype=torch.float64)
    j=torch.autograd.functional.jacobian(lambda x,y:center_projection(x,y,ones),(a,b))
    return np.sqrt(sum(g.square().sum(dim=(0,2)).numpy() for g in j))

def logdet_order(model):
    # Eight chart coordinates, two rows per observation. Greedy marginal information gain.
    rows=model.design[:,:,:8]
    cov=np.eye(8)*1e4
    used=np.zeros(len(rows),bool)
    order=np.empty(len(rows),int)
    for step in range(len(rows)):
        rc=rows@cov
        gains=rc@rows.transpose(0,2,1)+np.eye(2)
        det=gains[:,0,0]*gains[:,1,1]-gains[:,0,1]*gains[:,1,0]
        det[used]=-np.inf
        i=np.argmax(det)
        used[i]=True
        order[i]=len(rows)-step
        cov-=rc[i].T@np.linalg.solve(gains[i],rc[i])
        cov=(cov+cov.T)/2
    return order

def delete_one(model):
    n=len(model.design)
    total=model.grams.sum(0)
    ev,vec=np.linalg.eigh((total-model.grams).reshape(n,9,9))
    h=vec[:,:,0].reshape(n,3,3)
    v=(h@model.center)@model.restore.T
    valid=(ev[:,1]-ev[:,0]>ev[:,-1]*1e-11)&(abs(v[:,2])>=1e-8)&(n>4)
    pred=np.full((n,2),64.)
    pred[valid]=v[valid,:2]/v[valid,2:]/model.scale
    return pred,valid

def consistency(model,p,q):
    # Fit on complementary folds; only predict residuals for omitted correspondences.
    n=len(p); out=np.zeros(n)
    for fold in np.array_split(np.argsort(p[:,0],kind='stable'),min(3,n)):
        w=np.ones(n); w[fold]=0
        if np.count_nonzero(w)<4:
            continue
        eig,v=np.linalg.eigh((w@model.grams).reshape(9,9))
        if eig[1]-eig[0]<=1e-11*eig[-1]:
            continue
        xy=(np.c_[p,np.ones(n)]@model.left.T)@v[:,0].reshape(3,3).T@model.restore.T
        good=abs(xy[fold,2])>1e-8
        selected=fold[good]
        err=np.linalg.norm(xy[selected,:2]/xy[selected,2:]-q[selected],axis=1)
        out[selected]=1/(1+(err/3)**2)
    return out
