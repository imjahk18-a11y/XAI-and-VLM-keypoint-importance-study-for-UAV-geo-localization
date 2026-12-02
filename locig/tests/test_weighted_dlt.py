from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import numpy as np
import torch
from weighted_dlt import WeightedDLT
from locig import attribute
from baseline_selection import references

def validate():
    rows=[]
    for name,spread,outlier in [('regular',65,0),('outlier',65,30),('concentrated',3,0),('four_point',65,0)]:
        rng=np.random.default_rng(37)
        p=rng.normal(128,spread,(4 if name=='four_point' else 24,2))
        q=p*1.6+[15,45]+rng.normal(0,.2,p.shape)
        q[0,0]+=outlier
        model=WeightedDLT(p,q)
        w=rng.uniform(.5,1,len(p))
        xy,jac=model.solve(w,True)
        wt=torch.tensor(w,requires_grad=True)
        grams=torch.tensor(model.grams)
        proj=torch.tensor(model.restore@np.kron(np.eye(3),model.center))
        def auto(v):
            _,vs=torch.linalg.eigh((v@grams).reshape(9,9))
            h=proj@vs[:,0]
            return h[:2]/h[2]/model.scale
        ref=torch.autograd.functional.jacobian(auto,wt).detach().numpy().T
        fd=np.array([(model.solve(w+e)-model.solve(w-e))/2e-4 for e in np.eye(len(w))*1e-4])
        att,err=attribute(model,w,32)
        errors=[np.max(abs(ref-jac)),np.max(abs(fd-jac)),np.max(abs(err)),max(abs(model.solve(3*w)-xy))]
        assert max(errors)<2e-5,(name,errors)
        rows.append([name,*errors])
    try:WeightedDLT(np.eye(2).repeat(3,axis=0),np.eye(2).repeat(3,axis=0)).solve(np.ones(6))
    except ValueError:pass
    else:raise AssertionError('degeneracy accepted')
    return rows
if __name__=='__main__':
    import csv
    with (Path(__file__).resolve().parents[1]/'tables/gradient_validation.csv').open('w') as f:
        out=csv.writer(f);out.writerow(['case','autograd_max','finite_difference_max','completeness_max','scale_max']);out.writerows(validate())
