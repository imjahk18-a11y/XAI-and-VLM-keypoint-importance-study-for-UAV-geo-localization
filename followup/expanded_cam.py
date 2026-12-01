from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]/p) for p in ('scripts','block_control')]
from common import *
from gradcam import generate
from experiment_gpu import acquire
acquire()
old=PROJECT/'block_control/gradcam/oracle'
dest=PROJECT/'block_control/gradcam/expanded'
dest.mkdir(exist_ok=True)
for p in old.glob('*.npz'):
    if not (dest/p.name).exists():os.link(p,dest/p.name)
generate([(ROOT,r,dest/(frame_id(r)+'.npz')) for r in units('pilot')])

import runpy
runpy.run_path(str(PROJECT/'scripts/overlap_occlusion.py'))
