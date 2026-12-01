import csv,io,random,os,sys
from pathlib import Path
from collections import defaultdict
from zipfile import ZipFile
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import *
assert EXPANDED
old=PROJECT/'block_control/oracle'
seed=20261130
selected=load(old/'results/oracle_inputs.json');seen={frame_id(r) for r in selected}
inputs=load(PROJECT/'results/full_inputs.json')
with ZipFile(CONFIG['archive']) as z:
    def read(name):
        return list(csv.DictReader(io.TextIOWrapper(z.open(name))))
    samples=read('samples.csv');blocks={(r['set'],int(r['k'])):[int(r['block_x']),int(r['block_y'])] for r in read('block_index.csv')}
bykey={(r['set'],int(r['k'])):r for r in samples}
pool=defaultdict(list); diagnostics=[]
for r in inputs:
    ident=frame_id(r); key=(r['set'],r['k']);lab=bykey[key]; true=np.array([float(lab[k]) for k in ['map_x','map_y']]); oracle=np.array(blocks[key])
    reconstructed=256*oracle+256+128*np.array([float(lab['x_norm']),float(lab['y_norm'])])
    with np.load(PROJECT/'results/baseline'/(ident+'.npz')) as c:
        origin=c['block']*256; n=c['mask'].sum()
    inside=bool(np.all((true-origin>=0)&(true-origin<512)))
    theta=np.deg2rad(float(lab['theta'])); rot=np.array([[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]])
    polygon=(np.array([[-128,-128],[128,-128],[128,128],[-128,128]])@rot.T+true).astype('float32')
    tile=(origin+np.array([[0,0],[512,0],[512,512],[0,512]])).astype('float32')
    area,_=cv2.intersectConvexConvex(polygon,tile)
    residual=float(np.max(np.abs(true-reconstructed)))
    assert residual<.02 and np.all((true-oracle*256>=0)&(true-oracle*256<512))
    diagnostics.append(dict(frame=ident,scene=r['set'],center_inside=inside,nominal_overlap=np.clip(area/65536,0,1),coordinate_residual_px=residual,
                            lon=float(lab['lon']),lat=float(lab['lat']),map_x=true[0],map_y=true[1],inliers=n))
    if ident not in seen:pool[(r['set'],inside,n>=15)].append(r)
rng=random.Random(seed)
for group in pool.values():rng.shuffle(group)
keys=sorted(pool);rng.shuffle(keys)
while len(selected)<200:
    for key in keys:
        if pool[key] and len(selected)<200:selected.append(pool[key].pop())
def csvwrite(path,rows):
    with writing(path) as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
csvwrite(PROJECT/'block_control/tables/coordinate_audit.csv',diagnostics)
manifest=ROOT/'results/oracle_inputs.json'
if manifest.exists() and load(manifest)!=selected:raise ValueError('sampling plan changed')
save(manifest,selected)
save(ROOT/'state/block_ids.json',{frame_id(r):blocks[r['set'],r['k']] for r in selected})
csvwrite(ROOT/'results/evaluation/labels.csv',[{k:bykey[r['set'],r['k']][k] for k in ('set','k','map_x','map_y','flight','split')} for r in selected])
for d in ('baseline','xai','Qwen3-VL-2B-Instruct','Qwen3-VL-4B-Instruct','ablation_full'):
    dest=directory(d)
    for src in (old/'results'/d).glob('visloc_*'):
        if not (dest/src.name).exists():os.link(src,dest/src.name)
save(PROJECT/'followup/state/sample.json',dict(seed=seed,retained=30,target=200,minimum=100,strata=['scene','selected_tile_contains_truth','inliers_at_least_15'],max_roundtrip_px=max(x['coordinate_residual_px'] for x in diagnostics),included=sum(x['center_inside'] for x in diagnostics)))
