"""Build paper summaries from measured CSV files. Run from the project root."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
T=Path('tables')
def read(p):return pd.read_csv(p)
def saveplot(name):
    plt.tight_layout()
    for ext in ['png','pdf','svg']:plt.savefig(f'figures/{name}.{ext}',bbox_inches='tight',dpi=145)
    plt.close()
def build():
    ranks=read(T/'absolute_importance_metrics.csv')
    pairs=read(T/'paired_method_comparison.csv');pairs.to_csv(T/'statistical_significance.csv',index=False)
    allr=ranks[ranks.cohort=='all']
    def row(m,c='A',metric='spearman',target='localization'):
        g=allr[(allr.method==m)&(allr.condition==c)&(allr.metric==metric)&(allr.target==target)]
        return g.iloc[0] if len(g) else pd.Series(dtype=float)
    abl=read(T/'feature_ablation_metrics.csv').query("mode=='ransac' and direction=='top' and fraction==0.3")
    costs=read(T/'vlm_scaling_comparison.csv').query("cohort=='all_available'")
    random=read(T/'feature_ablation_metrics.csv').query("mode=='ransac' and direction=='random' and fraction==0.3")
    master=[]
    for m in dict.fromkeys([*allr.method,'Qwen3-VL-8B-Instruct']):
        rec={'method':m,'availability':'measured' if m in set(allr.method) else 'no validated inference'}
        for c in 'ABCD':
            r=row(m,c)
            for key in ['mean','lo95','hi95','n_valid']:rec[f'{c}_spearman_{key}']=r.get(key)
        for name,metric,target in [('localization_tau','kendall','localization'),('localization_top10','top10','localization'),('matching_faithfulness','spearman','matching')]:
            r=row(m,metric=metric,target=target)
            for key in ['mean','lo95','hi95','n_valid']:rec[name+'_'+key]=r.get(key)
        g=pd.concat([abl,random]);g=g[g.method==m]
        for k in ['delta_m','failure_rate','n','lo95','hi95']:rec['delete30_'+k]=g.iloc[0][k] if len(g) else None
        cost=costs[costs.method==m]
        for key in ['seconds','gpu_gib']:rec['inference_'+key]=cost.iloc[0][key] if len(cost) else None
        rec['attribution_seconds']=None
        rec['timing_note']='model-level inference recorded' if len(cost) else 'individual method timing unavailable'
        master.append(rec)
    df=pd.DataFrame(master)
    df.to_csv(T/'FINAL_MASTER_RESULTS.csv',index=False)
    (T/'FINAL_MASTER_RESULTS.md').write_text('# Method comparison\n\nA all, B center inside, C center outside, D Oracle. Signed mean within-frame correlations. Blank fields indicate unavailable measurements. Removal is 30% with robust refitting.\n\n'+df.to_markdown(index=False,floatfmt='.3f')+'\n')
    questions=[]
    def rq(num,contrast,e,lo,hi,n,note,status=None):
        questions.append(dict(RQ=num,contrast=contrast,effect=e,lo95=lo,hi95=hi,n=n,assessment=status or ('INCONCLUSIVE' if lo<=0<=hi else 'SUPPORTED' if lo>0 else 'NOT_SUPPORTED'),interpretation=note,scope='One matcher and dataset. Exploratory contrasts.'))
    for q,m in [(1,'integrated_gradients'),(2,'Qwen3-VL-4B-Instruct')]:
        r=row(m);rq(q,m+' vs leave-one-out utility',r['mean'],r.lo95,r.hi95,r.n_valid,'Positive association hypothesis. Frame means with scene-cluster interval.')
    for num,a,b in [(3,'integrated_gradients','Qwen3-VL-4B-Instruct'),(5,'Qwen3-VL-2B-Instruct','Qwen3-VL-4B-Instruct'),(6,'confidence','integrated_gradients')]:
        r=pairs.query("condition=='A' and target=='localization' and method1==@a and method2==@b").iloc[0]
        sign=-1 if num in (5,6) else 1
        lo,hi=sorted([sign*r.lo95,sign*r.hi95])
        rq(num,(a+' minus '+b) if sign==1 else (b+' minus '+a),sign*r.mean_diff,lo,hi,r.n,f'Paired scene test, Holm p={r.p_holm:.4g}. All method contrasts in statistical_significance.csv.','INCONCLUSIVE' if r.p_holm>=.05 else ('SUPPORTED' if sign*r.mean_diff>0 else 'NOT_SUPPORTED'))
    r=read('block_control/tables/tile_condition_interaction.csv').query("xai=='integrated_gradients' and vlm=='Qwen3-VL-2B-Instruct' and metric=='spearman'").iloc[0]
    rq(4,'Oracle minus original change in IG minus 2B',r.delta_D,r.lo95,r.hi95,r.n,'Paired change in ranking gap conditional on selected control sample.')
    qs=pd.DataFrame(questions).sort_values('RQ');qs.to_csv(T/'research_question_summary.csv',index=False)
    for metric,name in [('top10','top_k_overlap'),('spearman','tile_condition_importance')]:
        g=allr[(allr.target=='localization')&(allr.metric==metric)]
        fig,ax=plt.subplots(figsize=(10,6))
        for i,c in enumerate(['A'] if metric=='top10' else 'ABCD'):
            v=g[g.condition==c].set_index('method').reindex(df.method)
            ax.errorbar(np.arange(len(v))+(i-1.5)*.12,v['mean'],yerr=[abs(v['mean']-v.lo95),abs(v.hi95-v['mean'])],fmt='.',label=c)
        ax.set_xticks(np.arange(len(df)),df.method,rotation=60,ha='right');ax.set_ylabel(metric+' (scene bootstrap 95% CI)');ax.legend();saveplot(name)
    file=T/'frame_ig_qwen.csv'
    source=Path('followup/state/frame_ranks.csv')
    if source.is_file():
        data=read(source).query("condition=='A' and target=='localization' and method in ['integrated_gradients','Qwen3-VL-4B-Instruct']").pivot(index='frame',columns='method',values='spearman').dropna()
        data.to_csv(file,index=False)
    g=read(file);plt.scatter(g.integrated_gradients,g['Qwen3-VL-4B-Instruct'],s=6,alpha=.3)
    plt.xlabel('IG vs utility (Spearman)');plt.ylabel('Qwen4B vs utility (Spearman)');plt.title(f'Paired frame correlations (n={len(g)})');saveplot('xai_vlm_scatter')
    return df,qs
if __name__=='__main__':build()
