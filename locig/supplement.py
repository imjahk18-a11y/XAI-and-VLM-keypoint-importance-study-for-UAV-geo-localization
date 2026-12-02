"""Fixed diagnostic analyses. Their outputs never enter model selection."""
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[key]='1'
import sys
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from analyze_results import records,table,summaries
from data_adapter import ROOT,ROOTS,read_frame,projected,load_json,magsac,HOME
from frame_experiment import get_attribution
from attribution_baselines import variants
from weighted_dlt import WeightedDLT
from geometric_baselines import rank,spatial,consistency,logdet_order,delete_one

def main():
    raw,frozen=records(); groups=[];hard=[];runs=[];grid=[]
    labels=pd.read_csv(ROOT/'results/evaluation/labels.csv')
    labels.index=labels.apply(lambda r:f"{r['set']}_k{r['k']:03d}",axis=1)
    for cond,r in raw:
        root=ROOTS[cond]; frame=r['frame'];c=read_frame(root,frame);idx=np.flatnonzero(c['mask'])
        vectors=np.array(r['vectors'])
        gt=labels.loc[frame,['map_x','map_y']].to_numpy(float)/4-c['block']*64
        base=projected(c['H'])
        ref=r['predictions']['Original']['error']
        methods=['Confidence','Geometry','Jacobian','LocIG','LocIG+Reliability','Max-logDet']
        orders={}; n=len(idx)
        if base is not None and n>=4:
            p,q=c['p'][idx],c['q'][idx]; model=WeightedDLT(p,q)
            w=np.ones(n)
            try:
                _,j=model.solve(w,True)
                cf=consistency(model,p,q); conf=c['confidence'][idx]
                rel=np.clip((.2+.8*cf)*(.5+.5*conf)*(.75+.25*rank(spatial(p,q))),.2,1)
                orders.update(Confidence=conf,Geometry=rel,Jacobian=np.linalg.norm(j,axis=1))
                orders['Max-logDet']=logdet_order(model)
                if len(vectors):
                    s=np.linalg.norm(vectors,axis=1)
                    orders.update(LocIG=s)
                    orders['LocIG+Reliability']=np.clip(rel*(1-(1-rel)*rank(s)*.8),.2,1)
            except (ValueError,np.linalg.LinAlgError):
                pass
        def score(weights):
            try:
                out=model.solve(weights)
                if np.linalg.norm(out-base)<=16:
                    return float(np.linalg.norm(out-gt)),False
            except (ValueError,np.linalg.LinAlgError):
                pass
            return ref,True
        for m in methods:
            for f in (0,.05,.1,.2,.3,.5):
                error,fallback=ref,True
                if m in orders:
                    keep=np.ones(n)
                    keep[np.argsort(orders[m],kind='stable')[:int(np.ceil(f*n))]]=0
                    error,fallback=score(keep)
                hard.append([cond,r['split'],m,f,error,fallback])
        if r['pilot'] and cond=='selected':
            for name in ['confidence','anchor','multi']:
                for steps in [8,16,32,64]:
                    err=ref;rho=np.nan
                    if 'Geometry' in orders:
                        try:
                            v,_=get_attribution(model,variants(p,conf)[name],steps)
                            s=np.linalg.norm(v,axis=1)
                            err,_=score(np.clip(rel*(1-(1-rel)*rank(s)*.8),.2,1))
                            disp=np.linalg.norm(delete_one(model)[0]-model.solve(np.ones(n)),axis=1)
                            if np.ptp(s) and np.ptp(disp):
                                rho=spearmanr(s,disp).statistic
                        except (ValueError,np.linalg.LinAlgError):
                            pass
                    grid.append([name,steps,err,rho])
        if len(vectors):
            a=load_json(root/'results/ablation_full'/(frame+'.json'))
            grouped={}
            for row in a['rows']:
                vals=a['values'].get(row['method'])
                k=row['n']
                if vals is None or k<2 or k>=n:
                    continue
                z=np.asarray(vals,float)
                if not np.isfinite(z).all():continue
                order=np.argsort(-z)
                if z[order[k-1]]==z[order[k]]:continue
                ids=tuple(sorted(order[:k]))
                grouped[(row['mode'],ids)]=(np.linalg.norm(vectors[list(ids)].sum(axis=0)),abs(row['delta_m']))
            for mode in ['fixed','ransac']:
                pairs=np.array([v for (m,_),v in grouped.items() if m==mode])
                if len(pairs)>=3 and np.all(np.ptp(pairs,axis=0)>0):
                    groups.append([cond,r['split'],mode,float(spearmanr(*pairs.T).statistic),len(pairs)])
        # Standalone wall-clock benchmark on cached pilot geometry including method-specific work.
        if cond=='selected' and r['pilot']:
            for method in ['Original','Confidence','Geometry','Jacobian','LocIG','LocIG+Reliability','Max-logDet']:
                def run():
                    if method=='Original':
                        return projected(magsac(c['p'],c['q'])[0])
                    if base is None or n<4:return base
                    mdl=WeightedDLT(c['p'][idx],c['q'][idx]); weights=np.ones(n)
                    conf2=c['confidence'][idx]
                    if method in ['Geometry','LocIG+Reliability']:
                        cf2=consistency(mdl,c['p'][idx],c['q'][idx])
                        rr=np.clip((.2+.8*cf2)*(.5+.5*conf2)*(.75+.25*rank(spatial(c['p'][idx],c['q'][idx]))),.2,1)
                        weights=rr
                    if method.startswith('LocIG'):
                        vv,_=get_attribution(mdl,variants(c['p'][idx],conf2)['confidence'],16)
                        ss=rank(np.linalg.norm(vv,axis=1))
                        weights=np.clip(rr*(1-(1-rr)*ss*.8),.2,1) if method.endswith('Reliability') else .2+.8*ss
                    elif method=='Confidence':weights=.2+.8*conf2
                    elif method=='Jacobian':weights=.2+.8*rank(np.linalg.norm(mdl.solve(weights,True)[1],axis=1))
                    elif method=='Max-logDet':weights=(logdet_order(mdl)>n-max(4,int(np.ceil(.8*n)))).astype(float)
                    pt=mdl.solve(weights)
                    return base if np.linalg.norm(pt-base)>16 else pt
                timings=[]
                for repeat in range(4):
                    start=time.perf_counter()
                    try: run()
                    except (ValueError,np.linalg.LinAlgError):pass
                    if repeat:timings.append(1000*(time.perf_counter()-start))
                runs.append([method,frame,np.median(timings)])
    h=pd.DataFrame(hard,columns=['map','split','method','fraction','error','fallback'])
    table('hard_retention',summaries(h,['map','split','method','fraction'],lambda g:dict(n=len(g),rmse=np.sqrt(np.mean(g.error**2)),MAE=g.error.mean(),fallback_rate=g.fallback.mean())))
    t=pd.DataFrame(grid,columns=['reference','steps','error','rho'])
    table('integration_ablation',summaries(t,['reference','steps'],lambda g:dict(n=len(g),rmse=np.sqrt(np.mean(g.error**2)),valid=g.rho.count(),fixed_rho=g.rho.mean())))
    g=pd.DataFrame(groups,columns=['map','split','mode','rho','groups'])
    table('group_removal',summaries(g,['map','split','mode'],lambda x:dict(valid=len(x),rho=x.rho.mean(),mean_distinct_groups=x.groups.mean())))
    b=pd.DataFrame(runs,columns=['method','frame','ms'])
    table('standalone_runtime',summaries(b,['method'],lambda x:dict(n=len(x),mean_ms=x.ms.mean(),median_ms=x.ms.median(),p95_ms=x.ms.quantile(.95))))
if __name__=='__main__':
    main()
