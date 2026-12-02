import json
from pathlib import Path
import numpy as np
import pandas as pd
from src.data_adapter import HOME,atomic,load_json

T=HOME/'tables'
def table(name,df):
    path=T/name
    atomic(path.with_suffix('.csv'),df.to_csv(index=False))
    atomic(path.with_suffix('.md'),df.to_markdown(index=False,floatfmt='.5g'))
    atomic(path.with_suffix('.tex'),df.to_latex(index=False,escape=True,float_format=lambda x:f'{x:.5g}'))

def records():
    frozen=load_json(HOME/'state/frozen.json')
    paths=sorted((HOME/'state/frames'/frozen['code_sha256']).glob('*.json'))
    if len(paths)!=load_json(HOME/'state/data_readiness.json')['valid']:
        raise ValueError('incomplete final checkpoint set')
    return [(p.name.split('_',1)[0],load_json(p)) for p in paths], frozen

def frames(raw):
    preds=[];attr=[];hard=[];pilot=[];resource=[]
    for cond,r in raw:
        meta=dict(map=cond,split=r['split'],inside=r['inside'],scene=r['scene'],frame=r['frame'])
        for m,p in r['predictions'].items():
            preds.append(dict(**meta,method=m,**p))
        for stage,target,m,rho,tau,top in r['attribution']:
            attr.append(dict(**meta,stage=stage,target=target,method=m,rho=rho,tau=tau,top10=top))
        hard.extend(dict(**meta,**v) for v in r['removal'])
        if cond=='selected' and r['pilot']:
            pilot.extend(dict(**meta,**x) for x in r['tuning'])
        resource.append(dict(**meta,pilot=r['pilot'],seconds=r['seconds'],rss=r['rss'],attributed=bool(r['vectors']),reason=r['reason']))
    return [pd.DataFrame(rows) for rows in [preds,attr,hard,pilot,resource]]

def metrics(g):
    x=g.error.to_numpy()
    result=dict(n=len(x),scenes=g.scene.nunique(),RMSE=np.sqrt(np.mean(x*x)),MAE=x.mean(),median=np.median(x),p90=np.quantile(x,.9),p95=np.quantile(x,.95))
    for k in (5,10,20,50,100):
        result['recall'+str(k)]=np.mean(x<=k)
    result.update(failure_rate=g.failed.mean(),fallback_rate=g.fallback.mean(),cpu_ms=g.seconds.mean()*1000)
    return result

def arrays(g,columns):
    clusters=g.groupby('scene')[columns].sum()
    n=g.groupby('scene').size().to_numpy()
    ix=np.random.default_rng(20261202).integers(0,len(n),(2000,len(n)))
    return clusters.to_numpy(),n,ix

def attr_metrics(g):
    a,n,ix=arrays(g,['rho'])
    sample=a[:,0][ix].sum(1)/n[ix].sum(1)
    lo,hi=np.quantile(sample,[.025,.975]) if len(n)>1 else (np.nan,np.nan)
    return dict(valid=len(g),scenes=len(n),rho=g.rho.mean(),rho_lo=lo,rho_hi=hi,tau=g.tau.mean(),top10=g.top10.mean())

def summaries(df,grouping,func):
    return pd.DataFrame([dict(**dict(zip(grouping,keys if isinstance(keys,tuple) else (keys,))),**func(g)) for keys,g in df.groupby(grouping)])

def contrasts(df,attr,m5):
    rows=[]
    def compare(wide,a,b,metric):
        z=wide[[a,b]].dropna().reset_index()
        if len(z)<2:return
        aa=z[a].to_numpy(); bb=z[b].to_numpy()
        if metric=='RMSE':
            aa=aa**2;bb=bb**2
        transform=np.sqrt if metric=='RMSE' else lambda x:x
        sums,n,ix=arrays(z.assign(A=aa,B=bb),['A','B'])
        boot=sums[ix].sum(axis=1)/n[ix].sum(axis=1)[:,None]
        effect=transform(aa.mean())-transform(bb.mean())
        lo,hi=np.quantile(transform(boot[:,0])-transform(boot[:,1]),[.025,.975])
        d=sums[:,0]-sums[:,1]
        rng=np.random.default_rng(908)
        randomized=rng.choice([-1,1],size=(2000,len(n)))@d
        prob=(1+(np.abs(randomized)>=abs(d.sum())-1e-12).sum())/2001
        rows.append(dict(metric=metric,A=a,B=b,n=len(z),scenes=len(n),delta=effect,lo95=lo,hi95=hi,p_cluster_signflip=prob))
    z=df.query("map=='selected' and split=='heldout'").pivot(index=['frame','scene'],columns='method',values='error')
    for m in ['Original','Geometry','Jacobian+Reliability','Uniform']:
        compare(z,m5,m,'RMSE')
    for stage in ['fixed','magsac']:
        sub=attr.query("map=='selected' and split=='heldout' and target=='displacement' and stage==@stage")
        z=sub.pivot(index=['frame','scene'],columns='method',values='rho')
        for m in ['Jacobian','integrated_gradients']:
            compare(z,'LocIG',m,'Spearman '+stage)
    result=pd.DataFrame(rows)
    order=result.p_cluster_signflip.sort_values().index
    result.loc[order,'p_holm']=np.minimum(1,np.maximum.accumulate(result.loc[order,'p_cluster_signflip'].values*np.arange(len(order),0,-1)))
    return result

def summarize(raw,frozen):
    pred,attr,hard,pilot,usage=frames(raw)
    def bycondition(df):
        return pd.concat([df.assign(condition=df['map'].map({'selected':'A','oracle':'D'})),df[df['map']=='selected'].assign(condition=lambda g:np.where(g.inside,'B','C'))],ignore_index=True)
    pp=bycondition(pred); pp=pd.concat([pp,pp.assign(split='all')])
    aa=bycondition(attr)
    accuracy=summaries(pp,['condition','split','method'],metrics)
    at=summaries(aa,['condition','split','stage','target','method'],attr_metrics)
    counts=accuracy.query("method=='Original' and split!='all'")[['condition','split','n']]
    at=at.merge(counts,on=['condition','split'])
    at['undefined_or_unavailable']=at.n-at.valid
    held=accuracy.query("condition=='A' and split=='heldout'").copy()
    master=held.merge(at.query("condition=='A' and split=='heldout' and stage=='magsac' and target=='displacement'")[['method','rho','valid']],on='method',how='outer')
    # Composite estimators reuse the same LocIG attribution vector.
    loc=at.query("condition=='A' and split=='heldout' and stage=='magsac' and target=='displacement' and method=='LocIG'").iloc[0]
    master.loc[master.method.str.startswith('LocIG+'),['rho','valid']]=[loc.rho,loc.valid]
    stats=contrasts(pred,attr,frozen['method'])
    curve=summaries(hard,['map','split','method','fraction'],lambda g:dict(n=len(g),rmse=np.sqrt(np.mean(g.error**2)),median=g.error.median(),fallback_rate=g.fallback.mean()))
    tune=summaries(pilot,['reference','steps'],lambda g:dict(attempts=len(g),valid=g.ok.sum(),mean_ms=g.seconds.mean()*1000,max_component_residual_m=g.component_residual_m.max(),mean_vector_norm_m=g.mean_norm_m.mean()))
    bench=summaries(usage,['map','split'],lambda g:dict(n=len(g),valid_attribution=g.attributed.sum(),seconds=g.seconds.sum(),mean_ms=g.seconds.mean()*1000,p95_ms=g.seconds.quantile(.95)*1000,peak_process_MiB=g.rss.max()/2**20))
    for name,data in [('localization_accuracy',accuracy),('heldout_results',held),('ablation_study',accuracy[accuracy['split']!='all']),('attribution_comparison',at),('baseline_comparison',master),('FINAL_MASTER_RESULTS',master),('statistical_significance',stats),('runtime_benchmark',bench),('hard_selection',curve),('integration_pilot',tune)]:
        table(name,data)
    return pred,at,accuracy,stats,curve,usage,master,tune
