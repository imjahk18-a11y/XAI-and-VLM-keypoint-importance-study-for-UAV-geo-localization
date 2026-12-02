import numpy as np
import pytest
import torch
from test_weighted_dlt import WeightedDLT,attribute
from torch_dlt import center_projection
from projection import project

@pytest.mark.parametrize('solver',['svd','eigh'])
@pytest.mark.parametrize('n',[4,19])
def test_projective_recovery_and_gradient(n,solver):
    rng=np.random.default_rng(419)
    p=rng.uniform(10,245,(n,2))
    h=np.array([[1.2,.11,20.],[-.04,1.4,30.],[.0007,-.0003,1.]])
    y=np.c_[p,np.ones(n)]@h.T
    q=y[:,:2]/y[:,2:]
    point=h@[128,128,1]
    w=torch.tensor(rng.uniform(.3,1,n),requires_grad=True)
    fun=lambda z:center_projection(torch.tensor(p),torch.tensor(q),z,solver)
    np.testing.assert_allclose(fun(w).detach(),point[:2]/point[2]/4,atol=1e-8)
    q[-1]+=[.3,-.2]
    expected=WeightedDLT(p,q).solve(w.detach().numpy(),True)
    np.testing.assert_allclose(torch.autograd.functional.jacobian(fun,w).T,expected[1],atol=2e-7)

def test_invalid_support_and_projection():
    p=torch.arange(10,dtype=torch.float64).reshape(-1,2)
    for w in [torch.ones(5,dtype=torch.float64),torch.tensor([1.,1.,0.,0.,0.],dtype=torch.float64)]:
        with pytest.raises(ValueError):
            center_projection(p,p,w)
    with pytest.raises(ValueError):
        project(torch.eye(3),torch.tensor([1.,1.,0.]))
