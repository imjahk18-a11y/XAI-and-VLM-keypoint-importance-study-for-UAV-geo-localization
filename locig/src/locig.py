import numpy as np
from numpy.polynomial.legendre import leggauss
from functools import lru_cache
@lru_cache
def quadrature(steps):
    x,w=leggauss(steps)
    return (1+x)/2,w/2

def attribute(model,reference,steps=16):
    target=np.ones(len(reference))
    delta=target-reference
    alpha,weights=quadrature(steps)
    integral=np.zeros((len(target),2))
    for a,w in zip(alpha,weights):
        _,g=model.solve(reference+a*delta,True)
        integral+=w*g
    vectors=delta[:,None]*integral
    residual=vectors.sum(axis=0)-(model.solve(target)-model.solve(reference))
    return vectors,residual
