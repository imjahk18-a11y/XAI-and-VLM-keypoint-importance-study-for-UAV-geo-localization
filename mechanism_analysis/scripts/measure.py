"""Offline matched-frame interventions. Intermediate records stay local."""
import sys,time,os,gzip,pickle,zlib
from pathlib import Path
M=Path(__file__).resolve().parents[1]; P=M.parent
sys.path.insert(0,str(P/'followup'))
from lib import frame,frame_id,allrows,E,Q,CONFIG,load
import numpy as np,pandas as pd,cv2
from scipy.stats import rankdata,kendalltau
from scipy.spatial.distance import cdist
from scipy.sparse.csgraph import connected_components
from imatch.geometry import magsac
cv2.setNumThreads(1)
SEED=20261201
LAB=pd.read_csv(P/'results/evaluation/labels.csv').set_index(['set','k'])
INSIDE=pd.read_csv(P/'block_control/tables/coordinate_audit.csv').set_index('frame').center_inside
CONTROL=[frame_id(r) for r in allrows(E)]
def mean(x):
    x=np.asarray(x,float);return np.mean(x[np.isfinite(x)]) if np.isfinite(x).any() else np.nan
def rho(x,y):
    x,y=np.asarray(x),np.asarray(y);ok=np.isfinite(x)&np.isfinite(y);x,y=x[ok],y[ok]
    if len(x)<2 or not np.ptp(x) or not np.ptp(y):return np.nan
    return np.corrcoef(rankdata(x),rankdata(y))[0,1]
def metrics(x,y,tie,other):
    ok=np.isfinite(x)&np.isfinite(y);x,y=x[ok],y[ok]
    if not len(x):return [np.nan]*3
    k=max(1,int(np.ceil(.1*len(x))))
    ov=len(set(np.lexsort((tie[ok],-x))[:k])&set(np.lexsort((other[ok],-y))[:k]))/k
    return [rho(x,y),kendalltau(x,y).statistic if len(x)>1 and np.ptp(x) and np.ptp(y) else np.nan,ov]
def fitting(c,ids,removed,mode):
    active=np.ones(len(c['p']),bool) if mode=='robust' else c['mask'].copy()
    active[removed]=False;index=np.flatnonzero(active);p,q=c['p'][index],c['q'][index]
    keep=np.zeros(len(active),bool);probes=np.array([[128,128,1],[16,16,1],[240,16,1],[16,240,1],[240,240,1]])
    if len(index)>=4:
        try:
            if mode=='fixed':h=cv2.findHomography(p,q,0)[0];inside=np.ones(len(index),bool)
            else:_,_,h,inside=magsac(p,q)
            if h is not None:
                xy=probes@h.T
                if np.isfinite(xy).all() and abs(xy[0,2])>=1e-8:
                    projected=xy[:,:2]/np.where(abs(xy[:,2:])<1e-8,np.nan,xy[:,2:])
                    keep[index[inside]]=True
                    return (projected+c['block']*256)/4,keep,False
        except cv2.error:pass
    return np.tile((c['block']*256+256)/4,(5,1)),keep,True
def work(task):
    cond,idx,row=task;ident=frame_id(row);root=P if cond=='A' else E
    dest=M/'evaluation'/cond/(ident+'.pkl.gz')
    if dest.exists():return
    start=time.monotonic();dest.parent.mkdir(exist_ok=True,parents=True)
    a,c,ids,v=frame(root,ident);n=len(ids);truth=LAB.loc[(row['set'],row['k']),['map_x','map_y']].to_numpy(float)/4
    assert np.array_equal(ids,np.flatnonzero(c['mask'])) and np.array_equal(c['id'],np.arange(len(c['id'])))
    with np.load(root/'results/xai'/(ident+'.npz')) as x:assert np.array_equal(x['id'],c['id'])
    for model in Q[:3 if cond=='A' else 2]:
        assert set(map(int,load(root/'results'/model/(ident+'.json'))['ratings']))==set(c['id'])
    rand=np.random.default_rng(SEED+zlib.crc32(ident.encode()));tie=rand.permutation(n);other=rand.permutation(n)
    baseline,orig,failed=fitting(c,ids,[],'robust')
    out={}
    def add(table,**data):out.setdefault(table,[]).append(data)
    error=lambda xy:float(np.linalg.norm(xy[0]-truth))
    old=a['base']['ransac']['error_m'];signed=np.array([s['error_m']-old for s in a['single']['ransac']])
    details=ident in CONTROL
    if ident in CONTROL[:30]:
        reps=[]
        for k in range(10):
            cv2.setRNGSeed(k);p,mask,f=fitting(c,ids,[],'robust')
            reps.append(np.linalg.norm(p[0]-baseline[0]))
        add('reestimation_stability',maximum_displacement_m=max(reps),repeats=10,failed=float(failed))
    disp=[];moves=[];jac=[];changes=[];probe=[];combo=[];single_failed=[]
    for j,i in enumerate(ids):
        p,keep,f=fitting(c,ids,[i],'robust');moves.append(p[0]-baseline[0]);disp.append(np.linalg.norm(moves[-1]))
        single_failed.append(f)
        base_kept=orig.copy();base_kept[i]=False
        union=(base_kept|keep).sum();jac.append((base_kept&keep).sum()/union if union else np.nan)
        changes.append(int(keep.sum())-int(base_kept.sum()))
        probe.append(mean(np.linalg.norm(p-baseline,axis=1)))
        if details:
            if j==0:initial,_,_=fitting(c,ids,[],'inlier_robust')
            q,_,_=fitting(c,ids,[i],'inlier_robust');combo.append(error(q)-error(initial))
    disp=np.asarray(disp);moves=np.asarray(moves);probe=np.asarray(probe)
    fixed=np.array([s['error_m']-a['base']['fixed']['error_m'] for s in a['single']['fixed']])
    failures=np.array([s['failed'] for s in a['single']['ransac']],dtype=float)
    match=v.get('occlusion',np.full(n,np.nan))
    add('metric_validation',id_match=1,base_error_residual_m=abs(old-error(baseline)),n_inliers=n,fail=failed,fail_mask_disagreements=sum(failures!=single_failed),replay_mask_agreement=float(np.array_equal(orig,c['mask'])),nonnegative_displacement=int(np.all(disp>=0)),zero_signed=mean(signed==0))
    add('inlier_set_stability',jaccard=mean(jac),net_inlier_change=mean(changes),projected_change_m=mean(probe),rho_reselection_abs=rho(1-np.array(jac),abs(signed)) if n else np.nan,failure_rate=mean(failures))
    rnd=[rand.permutation(n) for k in range(30)]
    targets=dict(signed=signed,absolute=abs(signed),displacement=disp,matching=match,projection=probe,penalty50=signed+50*(failures-float(failed)))
    for m,variants in [(m,[z]) for m,z in v.items()]+[('random',rnd)]:
        for name,y in targets.items():
            arr=np.array([metrics(z,y,tie,other) for z in variants])
            add('alternative_utility_metrics',method=m,target=name,rho=mean(arr[:,0]),tau=mean(arr[:,1]),top10=mean(arr[:,2]))
        for name,y in [('fixed',fixed),('robust',signed)]+([('inlier_robust',np.asarray(combo))] if details else []):
            add('geometric_stage_comparison',method=m,mode=name,rho=mean([rho(z,y) for z in variants]))
    add('matching_localization_relationship',rho=rho(match,signed),rank_r_squared=rho(match,signed)**2)
    for m in [z for z in Q if z in v]:
        z=v[m];values,counts=np.unique(z,return_counts=True);prob=counts/max(n,1)
        cause='defined' if np.isfinite(rho(z,signed)) else ('baseline_failure' if failed else 'too_few' if n<2 else 'both_constant' if not np.ptp(z) and not np.ptp(signed) else 'constant_rating' if not np.ptp(z) else 'constant_utility' if not np.ptp(signed) else 'missing')
        assert all(float(x).is_integer() and 0<=x<=4 for x in values)
        add('vlm_score_resolution',method=m,unique_scores=len(values),variance=np.var(z) if n else np.nan,sd=np.std(z) if n else np.nan,modal_share=max(prob,default=np.nan),entropy=-sum(prob*np.log2(prob)),**{f'score_{i}':mean(z==i) for i in range(5)})
        randomized=[np.lexsort((perm,z)).argsort() for perm in rnd]
        add('vlm_tie_analysis',method=m,tie_rate=sum(counts*(counts-1))/(n*(n-1)) if n>1 else np.nan,rho=rho(z,signed),shuffled_ties=mean([rho(w,signed) for w in randomized]),random_same_histogram=mean([rho(z[w],signed) for w in rnd]))
        add('undefined_correlation_causes',method=m,cause=cause,count=1)
    for m in ['integrated_gradients','gradient_shap','grad_cam','confidence']:
        for levels in (0,2,3,5,10):
            z=v[m];w=z if not levels else np.floor((rankdata(z)-.5)*levels/max(n,1))
            add('xai_score_quantization_control',method=m,levels=levels,rho=rho(w,signed),paired_change=rho(w,signed)-rho(z,signed))
    if n>=2:
        pos=c['p'][ids]/256;dst=c['q'][ids]/512;dist=cdist(pos,pos);np.fill_diagonal(dist,np.inf)
        nd=np.sort(dist,axis=1);density=(dist<.1).sum(1)
        def components(adj):
            _,lab=connected_components(adj,directed=False);return np.bincount(lab)[lab]
        features={'neighbors_005':(dist<.05).sum(1),'neighbors_010':density,'neighbors_020':(dist<.2).sum(1),'nearest_distance':nd[:,0],'knn3':nd[:,:min(n-1,3)].mean(1),'knn5':nd[:,:min(n-1,5)].mean(1),'spatial_component':components(dist<.05)}
        with np.load(root/'results/baseline'/(ident+'.npz')) as b:
            sims=[]
            for tag,side in [('uav',0),('map',1)]:
                key=f'matched_d{side}'
                desc=(b[key] if key in b else b[f'd{side}'][b['ij'[side]]])[ids].astype(float)
                desc/=np.maximum(np.linalg.norm(desc,axis=1,keepdims=True),1e-12)
                sim=desc@desc.T;np.fill_diagonal(sim,-np.inf);sims.append(sim)
                features.update({tag+'_nearest_cosine':sim.max(1),tag+'_local_cosine':sim[np.arange(n),dist.argmin(1)],tag+'_n_cos08':(sim>.8).sum(1),tag+'_component':components(sim>.8)})
        # Similarity between normalized local homography design constraints.
        x,y=(pos-.5).T;u,w=(dst-.5).T
        design=np.c_[x,y,np.ones(n),-u*x,-u*y,-w*x,-w*y]
        design/=np.linalg.norm(design,axis=1,keepdims=True)
        gr=design@design.T;np.fill_diagonal(gr,-np.inf);features['constraint_similarity']=gr.max(1)
        for k,z in features.items():
            add('descriptor_redundancy_metrics' if k.startswith(('map','uav')) else 'spatial_redundancy_metrics',feature=k,value=mean(z))
            for m in ['integrated_gradients',Q[0]]:
                mismatch=abs(rankdata(v[m])-rankdata(signed))/n
                add('redundancy_utility_relationship',feature=k,method=m,rho_abs=rho(z,abs(signed)),rho_rank_error=rho(z,mismatch),rho_importance=rho(z,v[m]))
        if details:
            ii,jj=np.triu_indices(n,1);sim=(sims[0]+sims[1])/2
            scorelists={'near':-dist[ii,jj],'far':dist[ii,jj],'similar':sim[ii,jj],'dissimilar':-sim[ii,jj],'IG':v['integrated_gradients'][ii]+v['integrated_gradients'][jj],'Qwen2B':v[Q[0]][ii]+v[Q[0]][jj],'posthoc':signed[ii]+signed[jj],'random':rand.random(len(ii))}
            paircache={}
            for typ,z in scorelists.items():
                vals=[]
                for ix in np.argsort(-z,kind='stable')[:12]:
                    i,j=ii[ix],jj[ix]
                    if ix not in paircache:paircache[ix]=fitting(c,ids,ids[[i,j]],'robust')
                    p,_,f=paircache[ix];interaction=error(p)-old-signed[i]-signed[j]
                    vals.append([interaction,abs(interaction),np.linalg.norm(p[0]-baseline[0]-moves[i]-moves[j]),f])
                av=np.mean(vals,axis=0);add('pairwise_interaction',pair_type=typ,pairs=len(vals),signed=av[0],absolute=av[1],vector_residual_m=av[2],failure=av[3])
            spread= [int(rand.integers(n))]
            mind=cdist(pos,pos[spread]).ravel()
            for j in range(1,n):
                mind[spread]=-1;i=int(np.argmax(mind));spread.append(i);mind=np.minimum(mind,np.linalg.norm(pos-pos[i],axis=1))
            center=int(density.argmax())
            ranks={'concentrated':np.argsort(np.linalg.norm(pos-pos[center],axis=1)),'dispersed':spread,'high_redundancy':np.argsort(-sim.max(1)),'low_redundancy':np.argsort(sim.max(1))}
            oldtie=np.random.default_rng(CONFIG['seed']+zlib.crc32(ident.encode())).permutation(n)
            for m in ['integrated_gradients',Q[0],'confidence','leverage','posthoc_utility','random']:
                z=signed if m=='posthoc_utility' else v.get(m)
                ranks[m]=rand.permutation(n) if m=='random' else np.lexsort((oldtie,-z))
            oldgroups={(t['method'],t['fraction']):t for t in a['rows'] if t['mode']=='ransac' and t['method']!='random'}
            for m,order in ranks.items():
                for frac in CONFIG['full_fractions']:
                    which=np.asarray(order)[:max(1,int(np.ceil(frac*n)))];cache=oldgroups.get((m,frac))
                    if cache:joint=cache['delta_m'];f=cache['failed']
                    else:p,_,f=fitting(c,ids,ids[which],'robust');joint=error(p)-old
                    total=signed[which].sum()
                    add('group_interaction',method=m,fraction=frac,individual_sum=total,joint=joint,residual=joint-total,absolute=abs(joint-total),failure=float(f))
    out['metadata']=dict(frame=ident,scene=row['set'],condition=cond,inside=bool(INSIDE[ident]),n=n,error_m=old,failed=failed,seconds=time.monotonic()-start)
    tmp=dest.with_suffix('.tmp')
    with gzip.open(tmp,'wb',compresslevel=2) as fp:pickle.dump(out,fp)
    os.replace(tmp,dest)
