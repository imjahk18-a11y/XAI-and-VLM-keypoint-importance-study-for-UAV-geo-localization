import csv,sys,zlib
from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import rankdata,kendalltau
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from common import PROJECT as P,CONFIG,frame_id,load,save,writing,clock_time
F=P/'followup'; E=P/'block_control/expanded'
Q=['Qwen3-VL-'+s+'-Instruct' for s in ('2B','4B','8B')]
METHODS=['random','confidence','reprojection','leverage','spatial_distribution','grad_cam','gradient_shap','integrated_gradients','occlusion',*Q]
def table(name,df):
    with writing(P/name) as f:df.to_csv(f,index=False)
def doc(name,body):
    with writing(P/name) as f:f.write(body.rstrip()+'\n')
def fig(name):
    import matplotlib.pyplot as plt
    base=P/name;base.parent.mkdir(parents=True,exist_ok=True)
    plt.tight_layout()
    for ext in ['png','pdf','svg']:plt.savefig(base.with_suffix('.'+ext),bbox_inches='tight',dpi=145)
    plt.close()
def rng(ident):return np.random.default_rng(20261130+zlib.crc32(ident.encode()))
def ci(g,col,seed=20261130):
    good=g[['scene',col]].dropna()
    if good.empty:return np.nan,np.nan,np.nan
    stats=good.groupby('scene')[col].agg(['sum','count'])
    if len(stats)<2:return good[col].mean(),np.nan,np.nan
    ix=np.random.default_rng(seed).integers(len(stats),size=(1000,len(stats)))
    means=stats['sum'].to_numpy()[ix].sum(1)/stats['count'].to_numpy()[ix].sum(1)
    return good[col].mean(),*np.quantile(means,[.025,.975])
def frame(root,ident):
    ap=root/'results/ablation_full'/(ident+'.json')
    if not ap.exists():return None
    a=load(ap)
    ids=np.array(a['eligible'],int)
    with np.load(root/'results/baseline'/(ident+'.npz')) as f:c={k:f[k] for k in ('p','q','id','block','angle','mask','H','confidence')}
    vals={k:np.array(v) for k,v in a['values'].items() if k in METHODS}
    side=root/'results/overlap_occlusion'/(ident+'.npz')
    if 'occlusion' not in vals and side.exists():
        with np.load(side) as f:
            assert np.array_equal(c['id'],f['id'])
            vals['occlusion']=f['occlusion'][ids]
    if len(ids)>=2:
        # Mean distance to the three nearest *other* inliers on each normalized plane.
        k=min(4,len(ids))
        vals['spatial_distribution']=sum(cKDTree(c[t][ids]/scale).query(c[t][ids]/scale,k=k)[0][:,1:].mean(1) for t,scale in [('p',256.),('q',512.)])/2
    else:vals['spatial_distribution']=np.zeros(len(ids))
    tags=['selected'] if root==P else ['expanded','oracle']
    for t in tags:
        path=P/'block_control/gradcam'/t/(ident+'.npz')
        if path.exists():
            with np.load(path) as f:
                assert np.array_equal(c['id'],f['id'])
                vals['grad_cam']=f['scores'][ids]
            break
    for m in Q:
        vp=root/'results'/m/(ident+'.json')
        if vp.exists():
            v=load(vp)['ratings']
            if all(str(i) in v for i in ids):vals[m]=np.array([v[str(i)]['importance'] for i in ids])
    return a,c,ids,vals
def rankmetrics(v,target,tie,truth_tie):
    n=len(v)
    if not n:return [np.nan]*3
    k=max(1,int(np.ceil(.1*n)));top=len(set(np.lexsort((tie,-v))[:k])&set(np.lexsort((truth_tie,-target))[:k]))/k
    if n<2 or np.ptp(v)==0 or np.ptp(target)==0:return [np.nan,np.nan,top]
    return [np.corrcoef(rankdata(v),rankdata(target))[0,1],kendalltau(v,target).statistic,top]
def allrows(root):
    return load(root/('results/full_inputs.json' if root==P else 'results/oracle_inputs.json'))
