"""Hartley-normalized homogeneous DLT and coordinate derivatives in float64."""
import numpy as np

def normalize(points):
    xy = np.asarray(points, dtype=float)
    mean = xy.mean(axis=0)
    radius = np.mean(np.linalg.norm(xy-mean,axis=1))
    if radius < 1e-10:
        raise ValueError("coincident points")
    scale = np.sqrt(2)/radius
    matrix = np.eye(3)
    matrix[:2,:2] *= scale
    matrix[:2,2] = -scale*mean
    return (xy-mean)*scale, matrix

class WeightedDLT:
    def __init__(self, x, y, center=(128.,128.), pixels_per_unit=4.):
        if len(x)<4 or len(x)!=len(y):
            raise ValueError("at least four paired observations required")
        p, left = normalize(x)
        q, right = normalize(y)
        self.left = left
        self.center = left @ np.r_[center,1.]
        self.restore = np.linalg.inv(right)
        self.scale = pixels_per_unit
        homogeneous = np.column_stack([p,np.ones(len(p))])
        design = np.zeros((len(p),2,9))
        design[:,0,:3] = homogeneous
        design[:,1,3:6] = homogeneous
        design[:,:,6:] = -q[:,:,None]*homogeneous[:,None,:]
        self.design = design
        self.grams = np.einsum('nki,nkj->nij',design,design).reshape(-1,81)

    def solve(self,w,derivative=False):
        # A.T diag(w) A equals the Gram matrix of sqrt(w) times each row pair.
        w = np.asarray(w,float)
        if w.shape!=(len(self.design),) or not np.isfinite(w).all() or np.any(w<0) or np.count_nonzero(w)<4:
            raise ValueError("invalid correspondence weights")
        eig,vec=np.linalg.eigh((w@self.grams).reshape(9,9))
        h=vec[:,0]
        gap=eig[1:]-eig[0]
        if gap[0]<=max(eig[-1]*1e-11,1e-16):
            raise ValueError("unidentifiable homography")
        project=self.restore @ np.kron(np.eye(3),self.center)
        v=project@h
        if abs(v[2])<1e-8:
            raise ValueError("unbounded center")
        xy=v[:2]/v[2]
        if not derivative:
            return xy/self.scale
        dproject=(project[:2]-xy[:,None]*project[2])/v[2]/self.scale
        reduced=vec[:,1:]
        dh=((-reduced/gap)@reduced.T)
        gram_h=self.grams.reshape(-1,9,9)@h
        return xy/self.scale,gram_h@(dproject@dh).T
