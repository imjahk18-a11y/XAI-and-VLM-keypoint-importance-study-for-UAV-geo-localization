"""After all full-run dense analyses, retain matched descriptors and exact source IDs."""
import numpy as np
from common import *
for row in units(sys.argv[1]):
    ident=frame_id(row)
    if ident in {frame_id(r) for r in units('pilot')}:
        continue
    path=directory('baseline')/(ident+'.npz')
    with np.load(path) as z:
        if 'matched_d0' in z:
            continue
        data={k:z[k] for k in z.files if k not in ['d0','d1']}
        data['matched_d0']=z['d0'][data['i']]
        data['matched_d1']=z['d1'][data['j']]
    with writing(path,True) as f:
        np.savez_compressed(f,**data)
