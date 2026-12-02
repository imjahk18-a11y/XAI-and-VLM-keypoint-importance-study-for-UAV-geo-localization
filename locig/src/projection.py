"""Project a homogeneous point in differentiable CPU tensor arithmetic."""
import torch

def project(matrix, point):
    v=matrix @ point
    if not bool(torch.isfinite(v).all()) or abs(float(v[2].detach()))<1e-8:
        raise ValueError('singular center projection')
    return v[:2]/v[2]
