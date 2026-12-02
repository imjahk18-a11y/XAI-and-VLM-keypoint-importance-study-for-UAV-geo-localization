import itertools
import time
from collections import Counter
import pandas as pd
import numpy as np
from src.data_adapter import HOME,ROOT,ROOTS,inputs,load_json,read_frame,projected,magsac,save,atomic

def audit():
    start=time.time()
    checks=[]; replay=[]; inventory=[]; failures=[]
    for condition,root in ROOTS.items():
        manifest=inputs(root)
        labels=pd.read_csv(root/'results/evaluation/labels.csv')
        labels.index=labels.apply(lambda r:f"{r['set']}_k{r['k']:03d}",axis=1)
        assert labels.index.is_unique
        hist=pd.read_csv(ROOT/'tables/full_frames.csv').set_index('frame')
        for frame,scene in manifest.items():
            try:
                c=read_frame(root,frame)
                p,q,mask,ids=c['p'],c['q'],c['mask'],c['id']
                n=len(p)
                assert p.shape==q.shape==(n,2) and mask.shape==ids.shape==c['confidence'].shape==(n,) and mask.dtype==bool
                assert np.array_equal(ids,np.arange(n)) and all(len(np.unique(c[k]))==n for k in ['i','j'])
                assert np.isfinite([*p.flat,*q.flat,*c['confidence']]).all()
                assert c['angle'] in [0,90,180,270] and c['block'].shape==(2,) and c['H'].shape==(3,3)
                assert np.all((p>=0)&(p<256)) and np.all((q>=0)&(q<512))
                lab=labels.loc[frame]
                gt=lab[['map_x','map_y']].to_numpy(float)
                assert np.isfinite(gt).all()
                a=load_json(root/'results/ablation_full'/(frame+'.json'))
                assert a['frame']==frame and np.array_equal(a['eligible'],np.flatnonzero(mask))
                for folder in ['xai','overlap_occlusion']:
                    path=root/'results'/folder/(frame+'.npz')
                    if path.exists():
                        with np.load(path,allow_pickle=False) as z:
                            assert np.array_equal(z['id'],ids)
                            for k in set(z.files)&{'integrated_gradients','gradient_shap','occlusion'}:
                                assert z[k].shape==(n,)
                h,newmask=magsac(p,q)
                old,new=projected(c['H']),projected(h)
                def error(x):
                    return float(np.linalg.norm((np.array([64.,64.]) if x is None else x)+c['block']*64-gt/4))
                reference=hist.loc[frame,'error_m'] if condition=='selected' else a['base']['ransac']['error_m']
                same=old is None and new is None
                displacement=0. if same else (np.linalg.norm(old-new) if old is not None and new is not None else np.nan)
                replay.append(dict(condition=condition,frame=frame,mask_equal=np.array_equal(mask,newmask),cached_failed=old is None,replay_failed=new is None,center_difference_m=displacement,cached_error_m=error(old),replay_error_m=error(new),historical_error_m=reference,cached_error_delta_m=error(old)-reference))
                checks.append(dict(condition=condition,frame=frame,scene=scene,matches=n,inliers=int(mask.sum()),valid=True))
            except Exception as exc:
                checks.append(dict(condition=condition,frame=frame,scene=scene,valid=False))
                failures.append([condition,frame,type(exc).__name__,str(exc)])
        for folder in ['baseline','evaluation','xai','ablation_full','overlap_occlusion','fidelity_full','Qwen3-VL-2B-Instruct','Qwen3-VL-4B-Instruct','Qwen3-VL-8B-Instruct']:
            path=root/'results'/folder
            files=list(path.glob('*')) if path.exists() else []
            inventory.append(dict(condition=condition,folder=str(path.relative_to(ROOT)),files=sum(x.is_file() for x in files),expected_frames=len(manifest)))
    t=HOME/'tables'
    a=pd.DataFrame(checks); b=pd.DataFrame(replay)
    for name,df in [('data_availability',pd.DataFrame(inventory)),('cache_validation',a),('baseline_reproduction',b)]:
        atomic(t/(name+'.csv'),df.to_csv(index=False))
    status='READY_FOR_LOCAL_RESEARCH' if len(a)==1312 and a.valid.all() else ('PARTIALLY_READY' if a.valid.any() else 'MISSING_REQUIRED_DATA')
    save(HOME/'state/data_readiness.json',dict(status=status,valid=int(a.valid.sum()),errors=failures,seconds=time.time()-start))
    atomic(HOME/'reports/LOCAL_DATA_AUDIT.md',f"# Local cache audit\n\n{status}. Valid geometry and label joins {a.valid.sum()}/{len(a)}. Only inference-independent arrays were required. Counts are per condition.\n\n"+a.groupby('condition').valid.agg(['count','sum']).to_markdown()+'\n\nFull descriptors and imagery were outside this audit. Optional score coverage is reported separately by method.')
    stats=b.groupby('condition').agg(frames=('frame','size'),identical_masks=('mask_equal','sum'),cached_failures=('cached_failed','sum'),new_failures=('replay_failed','sum'),max_center_difference_m=('center_difference_m','max'),max_abs_cached_error_difference_m=('cached_error_delta_m',lambda v:v.abs().max()))
    atomic(HOME/'reports/BASELINE_VALIDATION.md','# Baseline replay\n\nSelected block and rotated-image coordinates held fixed. MAGSAC uses 3 px, 2000 iterations and confidence .995. Project (128,128), add block index times 256 px, divide by 4 px/m. Failed estimates use block center. Native replay differences are retained. Experiments use the original archived mask and pose.\n\n'+stats.to_markdown()+'\n\n'+str(b.groupby('condition').apply(lambda g:(g.replay_error_m-g.historical_error_m).abs().describe()).to_markdown()))
    return a

def split():
    scenes=inputs(ROOT)
    flights={k:v.split('_')[1] for k,v in scenes.items()}
    rng=np.random.default_rng(20261202)
    counts=Counter(flights.values())
    pairs=list(itertools.combinations(sorted(counts),2))
    rng.shuffle(pairs)
    dev=min(pairs,key=lambda pair:abs(sum(counts[x] for x in pair)-200))
    keys=sorted(k for k,v in flights.items() if v in dev)
    pilot=set(rng.choice(keys,30,replace=False))
    result={k:dict(scene=v,flight=flights[k],split='development' if flights[k] in dev else 'heldout',pilot=k in pilot) for k,v in scenes.items()}
    save(HOME/'state/split.json',result)
    return result
if __name__=='__main__':
    audit();split()
