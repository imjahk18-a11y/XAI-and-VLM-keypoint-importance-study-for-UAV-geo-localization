"""Prepare the fixed frame sample; expose only a block index to the matcher."""
import csv
import io
import random
from collections import defaultdict
from pathlib import Path
import sys
from zipfile import ZipFile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *

def prepare():
    if not ORACLE:
        raise RuntimeError('isolated Oracle workspace required')
    rows=load(PROJECT/'results/full_inputs.json')
    scenes=defaultdict(lambda:defaultdict(list))
    for row in rows:
        scenes[row['set'].split('_')[1]][row['set']].append(row)
    rng=random.Random(CONFIG['seed'])
    selected=[]
    for flight,segments in sorted(scenes.items()):
        for st in rng.sample(sorted(segments),min(3,len(segments))):
            selected.append(rng.choice(sorted(segments[st],key=lambda r:r['k'])))
    keys={frame_id(r) for r in selected}
    with ZipFile(CONFIG['archive']) as zipfile:
        with zipfile.open('block_index.csv') as f:
            blocks={f"{r['set']}_k{int(r['k']):03d}":[int(r['block_x']),int(r['block_y'])]
                    for r in csv.DictReader(io.TextIOWrapper(f)) if f"{r['set']}_k{int(r['k']):03d}" in keys}
    expected={}
    with (PROJECT/'results/evaluation/labels.csv').open() as f:
        for row in csv.DictReader(f):
            key=f"{row['set']}_k{int(row['k']):03d}"
            if key in keys:
                bx,by=blocks[key]
                assert 0<=float(row['map_x'])-bx*256<512 and 0<=float(row['map_y'])-by*256<512
                expected[key]=row
    if set(expected)!=keys or set(blocks)!=keys:
        raise ValueError('Oracle frame/label coverage mismatch')
    path=ROOT/'results/oracle_inputs.json'
    if path.exists() and load(path)!=selected:
        raise ValueError('saved sample differs')
    save(path,selected)
    save(ROOT/'state/block_ids.json',blocks)
    with writing(ROOT/'results/evaluation/labels.csv') as f:
        out=csv.DictWriter(f,fieldnames=list(next(iter(expected.values()))))
        out.writeheader()
        out.writerows(expected[k] for k in sorted(expected))
    print(len(selected),'frames',len(scenes),'flights',flush=True)

class SuppliedBlock:
    def __init__(self,city,indices):
        self.city=city
        self.indices=indices
    def candidates(self,uav):
        return [self.indices]

def baseline():
    import torch
    import numpy as np
    import cv2
    from baseline import get_matcher, measure, image
    if not ORACLE:
        raise RuntimeError('isolated Oracle workspace required')
    torch.set_num_threads(2);cv2.setNumThreads(2);torch.manual_seed(CONFIG['seed'])
    matcher=get_matcher('loma','cuda')
    matcher.m.matcher.eval()
    blocks=load(ROOT/'state/block_ids.json')
    with ZipFile(CONFIG['archive']) as z:
        for row in units('pilot'):
            ident=frame_id(row)
            dest=directory('baseline')/(ident+'.npz')
            if dest.exists():
                continue
            region=SuppliedBlock(image(z,row['region']),blocks[ident])
            torch.cuda.reset_peak_memory_stats()
            start=time.monotonic()
            data=measure(matcher,image(z,row['uav']),region,True)
            data.update(seconds=time.monotonic()-start,gpu_peak_bytes=torch.cuda.max_memory_allocated())
            with writing(dest,True) as f:
                np.savez_compressed(f,**data)
            pulse('oracle_baseline',ident)
if __name__=='__main__':
    from experiment_gpu import acquire
    acquire()
    {'prepare':prepare,'baseline':baseline}[sys.argv[1]]()
