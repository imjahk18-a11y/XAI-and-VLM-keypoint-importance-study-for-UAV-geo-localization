"""Attribution to the input of LoMa's projection, immediately after its explicit detach."""
import argparse
import zlib
import numpy as np
import torch
from common import *
from imatch.matchers import get_matcher

class MatchTarget:
    def __init__(self, model, cache):
        self.model=model
        def tensor(name):
            dtype=getattr(torch,str(cache[name+'_dtype']))
            return torch.tensor(cache[name],device='cuda',dtype=dtype).unsqueeze(0).contiguous()
        self.k=(tensor('k0'),tensor('k1'))
        self.d=(tensor('d0'),tensor('d1'))
        self.i=torch.tensor(cache['i'],device='cuda')
        self.j=torch.tensor(cache['j'],device='cuda')
        with torch.no_grad():
            self.original=self.scores(self.d)
            expected=torch.as_tensor(cache['confidence'],device='cuda')
            if not torch.allclose(self.original,expected,atol=2e-5,rtol=1e-4):
                raise ValueError('dense score reconstruction mismatch')

    def scores(self, descriptors):
        # Forward uses identical values through the fixed projection. The hook supplies
        # leaf tensors after LoMa.forward's detach for descriptor-level explanations.
        iterator=iter(descriptors)
        hook=self.model.input_proj.register_forward_pre_hook(lambda module, args:(next(iterator).contiguous(),))
        try:
            dense=self.model(*self.k,*self.d)['scores']
            return dense[0,self.i,self.j].float()
        finally:
            hook.remove()

    def integrated(self, method, seed, n=16):
        generator=torch.Generator(device='cuda').manual_seed(seed)
        totals=[torch.zeros_like(x,dtype=torch.float32) for x in self.d]
        for step in range(n):
            if method=='integrated_gradients':
                base=[torch.zeros_like(x) for x in self.d]
                end=self.d
                alpha=(step+.5)/n
            else:
                # Draw independent background descriptors from the same image, holding keypoints fixed.
                base=[x[:,torch.randint(x.size(1),(x.size(1),),device='cuda',generator=generator)] for x in self.d]
                end=[x+torch.randn(x.shape,device='cuda',generator=generator,dtype=x.dtype)*(.01*x.float().std())
                     for x in self.d]
                alpha=torch.rand((),device='cuda',generator=generator)
            delta=[e.float()-b.float() for e,b in zip(end,base)]
            inputs=[(b.float()+alpha*d).to(x.dtype).detach().requires_grad_() for b,d,x in zip(base,delta,self.d)]
            grads=torch.autograd.grad(self.scores(inputs).mean(),inputs)
            for total,g,diff in zip(totals,grads,delta):
                total.add_(g.float()*diff/n)
        points=totals[0][0,self.i].sum(-1)+totals[1][0,self.j].sum(-1)
        if not torch.isfinite(points).all():
            raise FloatingPointError('nonfinite attribution')
        return points.detach().cpu().numpy()

    @torch.no_grad()
    def perturb(self, ids, insert=False):
        desc=[torch.zeros_like(x) if insert else x.clone() for x in self.d]
        for x,original,index in zip(desc,self.d,[self.i,self.j]):
            chosen=index[ids]
            x[:,chosen]=original[:,chosen] if insert else 0
        return float(self.scores(desc).mean().item())

def main(scope):
    model=get_matcher('loma','cuda').m.matcher.eval().requires_grad_(False)
    out=directory('xai')
    for row in units(scope):
        ident=frame_id(row)
        path=out/(ident+'.npz')
        if path.exists():
            continue
        t=time.monotonic()
        torch.cuda.reset_peak_memory_stats()
        with np.load(directory('baseline')/(ident+'.npz')) as cache:
            target=MatchTarget(model,cache)
            scores={}
            seed=CONFIG['seed']+zlib.crc32(ident.encode())
            for method in ['integrated_gradients','gradient_shap']:
                scores[method]=target.integrated(method,seed) if len(target.i) else np.empty(0)
            if scope=='full' and len(target.i):
                scores['occlusion']=np.asarray([float(target.original.mean())-target.perturb([i]) for i in range(len(target.i))])
            with writing(path,True) as f:
                np.savez_compressed(f,id=cache['id'],seconds=time.monotonic()-t,
                    gpu_peak_bytes=torch.cuda.max_memory_allocated(),**scores)
        pulse('xai',ident)
if __name__=='__main__':
    from experiment_gpu import acquire
    acquire()
    ap=argparse.ArgumentParser()
    ap.add_argument('scope',choices=['pilot','full'])
    main(ap.parse_args().scope)
