"""Add the full experiment's occlusion condition for frames used in the pilot."""
from attribution import MatchTarget, get_matcher
from common import *
import numpy as np
model=get_matcher('loma','cuda').m.matcher.eval().requires_grad_(False)
for row in units('pilot'):
    ident=frame_id(row)
    out=directory('overlap_occlusion')/(ident+'.npz')
    if out.exists():
        continue
    with np.load(directory('baseline')/(ident+'.npz')) as c:
        target=MatchTarget(model,c)
        original=float(target.original.mean()) if len(target.i) else 0.
        vals=np.array([original-target.perturb([i]) for i in range(len(target.i))])
        with writing(out,True) as f:
            np.savez_compressed(f,id=c['id'],occlusion=vals)
    pulse('overlap_occlusion',ident)
