from measure import *
from lib import table
from collections import defaultdict
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests
import statsmodels.api as sm
T=M/'tables'
def output(name,d):table(T/(name+'.csv'),d)
def groups(d):
    a=d[d.condition=='A'];return pd.concat([d,a.assign(condition=np.where(a.inside,'B','C'))])
def summary(d,keys,fields):
    out=[]
    for key,g in groups(d).groupby(['condition',*keys],sort=False):
        if not isinstance(key,tuple):key=(key,)
        scene_id,inv=np.unique(g.scene,return_inverse=True);ns=len(scene_id)
        weights=np.random.default_rng(SEED).multinomial(ns,np.ones(ns)/ns,size=2000)
        for f in fields:
            x=g[f].to_numpy(float);ok=np.isfinite(x);counts=np.bincount(inv[ok],minlength=ns);total=np.bincount(inv[ok],weights=x[ok],minlength=ns)
            den=weights@counts;bs=(weights@total)[den>0]/den[den>0];lo,hi=np.quantile(bs,[.025,.975]) if len(bs) and (counts>0).sum()>1 else (np.nan,np.nan)
            out.append([*key,f,mean(x),np.median(x[ok]) if ok.any() else np.nan,lo,hi,ok.sum(),len(g)-ok.sum(),(counts>0).sum()])
    return pd.DataFrame(out,columns=['condition',*keys,'measure','mean','median','lo95','hi95','n','missing','scenes'])
def paired_group():
    data=[]
    for root,folder in [('A','removal'),('D','removal_oracle')]:
        for p in (P/'followup/state'/folder).glob('*.json'):
            local=load(p)['data'];lookup={(x[3],x[4]):x[9] for x in local if x[2]=='ransac' and x[5]==.3}
            for (m,dir),x in lookup.items():
                if dir!='top':continue
                for control,y in [('bottom',lookup.get((m,'bottom'))),('random',lookup.get(('random','random')))]:
                    if y is not None:data.append([root,p.stem,p.stem.rsplit('_k',1)[0],bool(INSIDE[p.stem]),m,control,x-y])
    df=pd.DataFrame(data,columns=['condition','frame','scene','inside','method','control','difference_m'])
    res=summary(df,['method','control'],['difference_m']);pp=[]
    for key,g in groups(df).groupby(['condition','method','control']):
        vals=g.groupby('scene').difference_m.mean()
        pp.append([*key,wilcoxon(vals).pvalue if np.any(vals!=0) else 1.])
    res=res.merge(pd.DataFrame(pp,columns=['condition','method','control','p']),on=['condition','method','control'])
    res['holm']=res.groupby('condition').p.transform(lambda x:multipletests(x,method='holm')[1]);output('paired_group_removal_comparison',res)
def main():
    buckets=defaultdict(list)
    for path in (M/'evaluation').glob('*/*.pkl.gz'):
        with gzip.open(path,'rb') as fp:d=pickle.load(fp)
        meta=d.pop('metadata')
        for name,rows in d.items():
            buckets[name].extend(dict(**r,frame=meta['frame'],scene=meta['scene'],condition=meta['condition'],inside=meta['inside']) for r in rows)
    data={k:pd.DataFrame(v) for k,v in buckets.items()}
    dims={'alternative_utility_metrics':['method','target'],'geometric_stage_comparison':['method','mode'],'vlm_score_resolution':['method'],'vlm_tie_analysis':['method'],'undefined_correlation_causes':['method','cause'],'xai_score_quantization_control':['method','levels'],'spatial_redundancy_metrics':['feature'],'descriptor_redundancy_metrics':['feature'],'redundancy_utility_relationship':['feature','method'],'pairwise_interaction':['pair_type'],'group_interaction':['method','fraction']}
    for name,d in data.items():
        keys=dims.get(name,[]);fields=[c for c in d if c not in [*keys,'frame','scene','condition','inside']]
        output(name,summary(d,keys,fields))
    paired_group()
    g=data['group_interaction']
    add=[]
    for key,part in g.groupby(['condition','scene','frame','inside','method']):
        add.append([*key,rho(part.individual_sum,part.joint),mean(np.sign(part.individual_sum)==np.sign(part.joint)),part.absolute.mean()])
    ad=pd.DataFrame(add,columns=['condition','scene','frame','inside','method','rho','sign_agreement','mae_m'])
    output('group_additivity_metrics',summary(ad,['method'],['rho','sign_agreement','mae_m']))
    # Directly paired target, estimator and tile changes on the same frames.
    idx=['frame','scene','inside','condition'];u=data['alternative_utility_metrics']
    contrasts=[]
    def contrast(d,keys,field,first,second,name):
        w=d.pivot(index=idx+keys,columns=field,values='rho')
        for label in [first,second]:
            if label not in w:return
        tmp=(w[first]-w[second]).rename('effect').reset_index();tmp['contrast']=name
        contrasts.append(tmp)
    contrast(u,['method'],'target','matching','signed','matching_minus_signed')
    contrast(u,['method'],'target','displacement','signed','displacement_minus_signed')
    stage=data['geometric_stage_comparison']
    for alt in ['robust','inlier_robust']:contrast(stage,['method'],'mode',alt,'fixed',alt+'_minus_fixed')
    effect=pd.concat(contrasts);output('mechanism_summary',summary(effect,['method','contrast'],['effect']))
    tile=u[u.target=='signed'].pivot(index=['frame','scene','inside','method'],columns='condition',values='rho').dropna().reset_index()
    tile['effect']=tile.D-tile.A;tile['condition']='D';output('paired_tile_mechanism',summary(tile,['method'],['effect']))
    udf=data['undefined_correlation_causes']
    counts=groups(udf).groupby(['condition','method','cause']).size().rename('frames').reset_index();output('undefined_correlation_causes',counts)
    # Cases with defined ranks. Cluster sandwich uncertainty and scene-held-out predictions.
    model=u[(u.target=='signed')&(u.method==Q[0])][idx+['rho']].merge(data['metric_validation'][idx+['n_inliers']],on=idx)
    for d,col in [(data['vlm_tie_analysis'].loc[lambda d:d.method==Q[0]],'tie_rate'),(data['inlier_set_stability'],'jaccard'),(data['spatial_redundancy_metrics'].query("feature=='neighbors_010'").rename(columns={'value':'density'}),'density')]:
        model=model.merge(d[idx+[col]],on=idx)
    rows=[]
    for cond,g in groups(model).groupby('condition'):
        cols=['n_inliers','tie_rate','jaccard','density'];g=g.dropna(subset=cols+['rho'])
        if len(g)<20:continue
        X=g[cols];X=(X-X.mean())/X.std().replace(0,1);X=sm.add_constant(X,has_constant='add')
        fit=sm.OLS(g.rho,X).fit(cov_type='cluster',cov_kwds={'groups':g.scene});pred=np.full(len(g),np.nan)
        for k,ss in enumerate(np.array_split(np.array(sorted(g.scene.unique())),5)):
            test=g.scene.isin(ss).to_numpy();pred[test]=sm.OLS(g.rho[~test],X[~test]).fit().predict(X[test])
        held=1-np.sum((pred-g.rho)**2)/np.sum((g.rho-g.rho.mean())**2)
        for col in cols:
            lo,hi=fit.conf_int().loc[col];rows.append([cond,col,fit.params[col],lo,hi,len(g),g.scene.nunique(),np.linalg.cond(X),held])
    output('multivariable_analysis',pd.DataFrame(rows,columns=['condition','predictor','beta','lo95','hi95','n','scenes','condition_number','held_out_r2']))
    # Private chart inputs, one row per frame or intervention. Only aggregated renders leave the server.
    data['group_interaction'][['individual_sum','joint','method','fraction']].to_pickle(M/'state/scatter.pkl')
    model.to_pickle(M/'state/models.pkl')
if __name__=='__main__':
    main()
    import subprocess
    subprocess.run([sys.executable,str(M/'scripts/sensitivity.py')],check=True)
