import os
for variable in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS']:
    os.environ[variable]='1'
os.environ['CUDA_VISIBLE_DEVICES']=''
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'src'))
import argparse
import hashlib
import json
import msvcrt
import shutil
import subprocess
import time
import traceback
import zlib
import cv2
import numpy as np
import pandas as pd
import psutil
import torch
import yaml
from data_adapter import HOME,ROOT,ROOTS,load_json,read_frame,save,atomic,inputs,magsac,projected
from frame_experiment import predict,historic_scores,targets,evaluate_scores,FRACTIONS,measure
from audit import audit,split
cv2.setNumThreads(1)
torch.set_num_threads(1)
STATE=HOME/'state'
PROGRESS=STATE/'progress.json'
START=time.time()
CONFIG=yaml.safe_load((HOME/'configs/experiment.yaml').read_text())

def log(msg):
    with (HOME/'logs/master.log').open('a',encoding='utf-8') as f:
        f.write(time.strftime('%Y-%m-%dT%H:%M:%S')+' '+msg+'\n')

def signature():
    paths=sorted((HOME/'src').glob('*.py'))+[HOME/'run_pipeline.py',HOME/'configs/experiment.yaml']
    return hashlib.sha256(b''.join(p.name.encode()+p.read_bytes() for p in paths)).hexdigest()

def process(root,frame,meta,lab):
    clock=time.perf_counter()
    c=read_frame(root,frame)
    idx=np.flatnonzero(c['mask'])
    extra=historic_scores(root,frame,c,idx)
    (_,baseline_time)=measure(lambda:projected(magsac(c['p'],c['q'])[0]))
    preds,scores,removal,tuning,vectors,times,reason=predict(c,extra,meta['pilot'] and root==ROOT,CONFIG['integration_steps'])
    # Labels first enter after all candidates have been predicted.
    gt=lab.loc[frame,['map_x','map_y']].to_numpy(float)/4-c['block']*64
    distance=lambda xy:float(np.linalg.norm(np.asarray(xy)-gt))
    for key,item in preds.items():
        item['error']=distance(item.pop('pos'))
    preds['Original']['seconds']=baseline_time
    for row in removal:
        row['error']=distance(row.pop('pos'))
    lookup={(row['method'],row['fraction']) for row in removal}
    for method in ['Confidence','Geometry','Jacobian','LocIG','Max-logDet','ExactLOO','integrated_gradients']:
        for ratio in FRACTIONS:
            if (method,ratio) not in lookup:
                removal.append(dict(method=method,fraction=ratio,error=preds['Original']['error'],fallback=True))
    attr=evaluate_scores(scores,targets(c,idx,gt),zlib.crc32(frame.encode())) if scores else []
    return dict(frame=frame,**meta,inside=bool(np.all((gt>=0)&(gt<128))),predictions=preds,removal=removal,attribution=attr,tuning=tuning,vector_ids=idx.tolist() if vectors else [],vectors=vectors,timing=times,reason=reason,seconds=time.perf_counter()-clock,rss=psutil.Process().memory_info().peak_wset)

def pipeline():
    if not (STATE/'data_readiness.json').exists():
        audit()
    if not (STATE/'split.json').exists():
        split()
    if load_json(STATE/'data_readiness.json')['valid']==0:
        raise RuntimeError('no valid cached inputs')
    sig=signature()
    splitmap=load_json(STATE/'split.json')
    valid=pd.read_csv(HOME/'tables/cache_validation.csv').query('valid')
    tasks=[];labels={}
    for cond,root in ROOTS.items():
        lab=pd.read_csv(root/'results/evaluation/labels.csv')
        lab.index=lab.apply(lambda r:f"{r['set']}_k{r['k']:03d}",axis=1)
        labels[cond]=lab
        for frame in valid.loc[valid.condition==cond,'frame']:
            meta=splitmap[frame]
            stage='oracle' if cond=='oracle' else ('pilot' if meta['pilot'] else meta['split'])
            tasks.append((stage,cond,frame,meta))
    jobdir=STATE/'frames'/sig
    jobdir.mkdir(parents=True,exist_ok=True)
    errors={};complete=0;recent=[]
    def update(phase,last=None,status='LOCAL_RESEARCH_RUNNING'):
        save(PROGRESS,dict(status=status,pid=os.getpid(),phase=phase,total=len(tasks),completed=complete,remaining=len(tasks)-complete,rate_frames_s=len(recent)/sum(recent) if recent and sum(recent)>0 else None,eta_s=(len(tasks)-complete)*sum(recent)/len(recent) if recent else None,checkpoint=last,failed=len(errors),code_sha256=sig,free_gib=shutil.disk_usage(HOME).free/2**30,elapsed_s=time.time()-START,git_auth='dry-run status in publication report',publication='see FINALIZATION_STATUS.json'))
    dev=[]
    for stage in ['pilot','development','freeze','heldout','oracle']:
        update(stage); log('phase '+stage)
        if stage=='freeze':
            if not dev:
                raise RuntimeError('no development results')
            methods=['Original','Geometry','Jacobian+Reliability','LocIG+Reliability','LocIG+Boost']
            summary={m:float(np.sqrt(np.mean([r['predictions'][m]['error']**2 for r in dev]))) for m in methods}
            method=min(methods[-2:],key=lambda m:summary[m])
            frozen=dict(code_sha256=sig,method=method,development_rmse=summary,config=CONFIG,development_frames=len(dev),split_sha256=hashlib.sha256((STATE/'split.json').read_bytes()).hexdigest())
            path=STATE/'frozen.json'
            if path.exists() and load_json(path)!=frozen:
                raise RuntimeError('frozen version differs; preserve prior study before starting a new version')
            if not path.exists():
                save(path,frozen)
            continue
        for _,cond,frame,meta in (x for x in tasks if x[0]==stage):
            if (STATE/'stop.request').exists():
                update(stage,status='STOPPED'); return
            if time.time()-START>CONFIG['phase_budget_hours']*3600 or shutil.disk_usage(HOME).free<CONFIG['min_free_gib']*2**30:
                raise RuntimeError('time or free space budget reached')
            path=jobdir/(cond+'_'+frame+'.json')
            if not path.exists():
                for attempt in range(3):
                    try:
                        r=process(ROOTS[cond],frame,meta,labels[cond]);save(path,r)
                        recent=(recent+[r['seconds']])[-40:]
                        break
                    except Exception as e:
                        log(f'{stage} {frame} attempt {attempt+1}: '+traceback.format_exc())
                        if attempt==2:
                            errors[frame]=str(e)
                            save(STATE/'errors.json',errors)
                            update(stage,status='FAILED')
                            raise
            complete+=1
            if stage in ('pilot','development'):
                dev.append(load_json(path))
            if complete%5==0 or complete==len(tasks):
                update(stage,path.name)
    update('analysis',status='EXPERIMENTS_FINISHED')
    script=HOME/'finalize_research.py'
    if script.exists():
        subprocess.run([sys.executable,str(script)],check=True)
        update('complete',status='LOCIG_RESEARCH_COMPLETED')

def main():
    (HOME/'logs').mkdir(exist_ok=True);STATE.mkdir(exist_ok=True)
    lock=(STATE/'run.lock').open('a+b')
    try:
        lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
    except OSError:
        lock.close();raise SystemExit('another runner holds the lock')
    try:
        save(STATE/'pid.json',dict(pid=os.getpid(),created=psutil.Process().create_time()))
        pipeline()
    except Exception:
        log(traceback.format_exc());raise
    finally:
        lock.close()
if __name__=='__main__':
    main()
