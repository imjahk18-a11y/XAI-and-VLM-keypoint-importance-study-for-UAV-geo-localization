from lib import *
from itertools import combinations
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import json
from scipy.stats import wilcoxon
from statsmodels.stats.multitest import multipletests
audit=[];raw=[];signals=[];loc=[];scaling=[]
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON key')
        d[k]=v
    return d
for root in (P,E):
    condition='A' if root==P else 'D'
    truths={(r['set'],int(r['k'])):np.array([float(r['map_x']),float(r['map_y'])]) for r in csv.DictReader((P/'results/evaluation/labels.csv').read_text().splitlines())}
    for r in allrows(root):
        ident=frame_id(r);scene=r['set']
        item=frame(root,ident)
        if item is None:continue
        a,c,ids,vals=item;g=rng(ident);tie=g.permutation(len(ids));tt=g.permutation(len(ids))
        vls={k:[v] for k,v in vals.items()}
        vls['random']=[g.permutation(len(ids)) for _ in range(30)]
        delta=truths[scene,r['k']]-256*c['block']
        inside=bool(np.all((delta>=0)&(delta<512)))
        loc.append(dict(frame=ident,scene=scene,condition=condition,inside=inside,**a['base']['ransac']))
        for metric,target in [('localization',np.array([v['error_m']-a['base']['ransac']['error_m'] for v in a['single']['ransac']])),
                              ('matching',vals.get('occlusion'))]:
            if target is None:continue
            for m,rep in vls.items():
                arr=np.array([rankmetrics(v,target,tie,tt) for v in rep])
                avg=[np.mean(x[np.isfinite(x)]) if np.isfinite(x).any() else np.nan for x in arr.T]
                raw.append([ident,scene,condition,inside,metric,m,len(ids),*avg])
        if root!=P:continue
        if len(ids)>=3:
            signals.append(pd.DataFrame(vals).corr(method='spearman'))
        for m in Q:
            vp=root/'results'/m/(ident+'.json')
            rec=dict(frame=ident,scene=scene,model=m,expected=len(c['id']),attempted=False,completed=False,
                     retry_errors=0,parse_errors=0,id_errors=0,missing=0,extra=0,duplicate=0,range_errors=0,reason_capped=0)
            cp=root/'state/checkpoints/per_id_json_v2'/m/(ident+'.json')
            if vp.exists() or cp.exists():
                rec['attempted']=True
                try:
                    v=json.loads((vp if vp.exists() else cp).read_text(),object_pairs_hook=unique)
                    ratings=v['ratings'];keys=set(map(int,ratings))
                    expect=set(map(int,c['id']))
                    rec.update(missing=len(expect-keys),extra=len(keys-expect),retry_errors=len(v['errors']),
                         reason_capped=v.get('reason_length_capped',0),seconds=v['seconds'],gpu_gib=v['gpu_peak_bytes']/1024**3)
                    rec['range_errors']=sum(any(z[k] not in range(5) for k in ('importance','spatial_usefulness','distinctiveness','semantic_agreement')) for z in ratings.values())
                    rec['id_errors']=sum('ID' in e.get('error','') for e in v['errors'])
                    rec['parse_errors']=sum(any(s in e.get('error','') for s in ('Expecting','delimiter','Unterminated','Extra data')) for e in v['errors'])
                    rec['completed']=vp.exists() and not any(rec[k] for k in ('missing','extra','range_errors'))
                    with np.load(root/'results/xai'/(ident+'.npz')) as x:assert np.array_equal(x['id'],c['id'])
                    assert np.array_equal(ids,np.flatnonzero(c['mask']))
                except (ValueError,KeyError,AssertionError) as exc:
                    rec['completed']=False;rec['error']=str(exc);rec['duplicate']=int('duplicate' in str(exc))
            audit.append(rec)
df=pd.DataFrame(raw,columns=['frame','scene','condition','inside','target','method','n_points','spearman','kendall','top10'])
audit=pd.DataFrame(audit);table('results/vlm_model_completion.csv',audit)
loc=pd.DataFrame(loc);table('followup/state/localizations.csv',loc)
source=df[df.condition=='A'];df=pd.concat([df,source.assign(condition=np.where(source.inside,'B','C'))])
stats=[];pairs=[]
for (cond,target),sub in df.groupby(['condition','target']):
    core=[k for k in METHODS if k!=Q[-1] and k in set(sub.method)]
    piv=sub.pivot(index=['scene','frame'],columns='method',values='spearman')
    ids=set(piv[core].dropna().index.get_level_values('frame'))
    for cohort,group in [('all',sub),('paired',sub[sub.frame.isin(ids)&sub.method.isin(core)])]:
        for method,ms in group.groupby('method'):
            for metric in ['spearman','kendall','top10']:
                mean,lo,hi=ci(ms,metric)
                stats.append(dict(condition=cond,target=target,cohort=cohort,method=method,metric=metric,mean=mean,
                  median=ms[metric].median(),sd=ms[metric].std(),lo95=lo,hi95=hi,n_valid=ms[metric].count(),frames=len(ms),scenes=ms.scene.nunique(),
                  n_target_frames=sub.frame.nunique(),method_unavailable_rate=1-sub.loc[sub.method==method,'frame'].nunique()/sub.frame.nunique(),undefined_rate=ms[metric].isna().mean()))
    for m1,m2 in combinations(core,2):
        if not ids:continue
        gap=(piv.loc[piv.index.get_level_values('frame').isin(ids),m1]-piv.loc[piv.index.get_level_values('frame').isin(ids),m2]).rename('gap').reset_index()
        mean,lo,hi=ci(gap,'gap');scene=gap.groupby('scene').gap.mean()
        p=wilcoxon(scene).pvalue if len(scene)>1 and np.any(scene!=0) else 1.
        pairs.append(dict(condition=cond,target=target,method1=m1,method2=m2,mean_diff=mean,lo95=lo,hi95=hi,n=len(gap),scenes=len(scene),p_scene=p))
st=pd.DataFrame(stats);pa=pd.DataFrame(pairs)
if len(pa):pa['p_holm']=pa.groupby(['condition','target']).p_scene.transform(lambda x:multipletests(x,method='holm')[1])
table('tables/absolute_importance_metrics.csv',st);table('tables/paired_method_comparison.csv',pa)
table('followup/state/frame_ranks.csv',df)
base=st[(st.condition=='A')&(st.target=='localization')&(st.cohort=='all')]
table('tables/geometric_baseline_comparison.csv',base)
def bars(data,col,title,name):
    plt.figure(figsize=(8,4));plt.barh(data.method,data[col]);plt.xlabel(title);fig(name)
for metric in ('spearman','kendall'):bars(base[base.metric==metric],'mean',metric,'figures/absolute_'+metric+'_comparison.png')
bars(base[(base.metric=='spearman')&base.method.isin(['random','confidence','leverage','reprojection','spatial_distribution'])],'mean','Mean Spearman','figures/geometric_baseline_comparison.png')
if signals:
    corr=pd.concat(signals).groupby(level=0).mean().reindex(columns=METHODS).dropna(axis=1,how='all')
    corr=corr.reindex(corr.columns)
    plt.figure(figsize=(8,7));plt.imshow(corr,vmin=-1,vmax=1,cmap='coolwarm');plt.xticks(range(len(corr)),corr.columns,rotation=75,ha='right');plt.yticks(range(len(corr)),corr.index);plt.colorbar();fig('figures/importance_correlation_heatmap.png')
summary=audit.groupby('model').agg(frames=('frame','size'),attempted=('attempted','sum'),success=('completed','sum'),missing_ids=('missing','sum'),retry_errors=('retry_errors','sum'),parse_errors=('parse_errors','sum'),id_errors=('id_errors','sum'),range_errors=('range_errors','sum'),capped_reasons=('reason_capped','sum')).reset_index()
doc('reports/VLM_COMPLETION_REPORT.md','# VLM 응답 검증\n\n'+summary.to_markdown(index=False)+'\n\n미시도와 실패를 구분했다. 비어 있는 대응점 집합은 점수가 필요한 사례에서 제외된다. 의미 환각은 자동 JSON 검증으로 판정할 수 없다. 표식 색을 지형 근거로 설명한 사례는 기존 LIMITATIONS.md에 보존했다. 실패율의 분모는 평가 시도 프레임이다.')
for _,rec in summary.iterrows():
    m=rec.model
    valid=audit[audit.completed & (audit.expected>0)]
    available=[v for v in Q if v in set(valid.model)]
    for cohort,models in [('2B_4B',Q[:2]),('all_available',available)]:
        if m not in models:continue
        intersection=set.intersection(*[set(valid[valid.model==v].frame) for v in models])
        wide=source[(source.target=='localization')&source.frame.isin(intersection)&source.method.isin(models)].pivot(index='frame',columns='method',values='spearman').dropna()
        ids=set(wide.index); q=source[(source.target=='localization')&(source.method==m)&source.frame.isin(ids)]
        cost=valid[(valid.model==m)&valid.frame.isin(ids)]
        avg,lo,hi=ci(q,'spearman')
        scaling.append(dict(cohort=cohort,method=m,common_frames=len(ids),mean=avg,lo95=lo,hi95=hi,top10=q.top10.mean(),seconds=cost.seconds.mean(),gpu_gib=cost.gpu_gib.max()))
scale=pd.DataFrame(scaling);table('tables/vlm_scaling_comparison.csv',scale)
for col,suffix in [('mean','correlation'),('seconds','latency'),('gpu_gib','gpu_memory')]:
    bars(scale[scale.cohort=='all_available'],col,col,'figures/vlm_size_vs_'+suffix+'.png')
doc('reports/GEOMETRIC_BASELINE_REPORT.md','# 기하 기준선\n\n'+base[base.metric=='spearman'][['method','mean','lo95','hi95','n_valid']].to_markdown(index=False,floatfmt='.3f')+'\n\nleverage는 정규화한 호모그래피 설계행렬 투영행렬의 대응쌍 두 대각원소 합이다. 추가한 spatial_distribution은 양 영상에서 크기 정규화 후 최근접 다른 inlier 최대 3개까지의 평균 거리를 양쪽에서 평균했다. 거리·영향력은 서로 다른 속성이다. Random은 프레임 ID와 20261130으로 결정한 30개 순위로 평가했다. 방법 간 효과·Holm 보정은 paired_method_comparison.csv에 기록했다.')
doc('reports/VLM_SCALING_REPORT.md','# 모델 크기 비교\n\n'+scale.to_markdown(index=False,floatfmt='.3f')+'\n\n공통 대응점 ID와 동일한 지역 영상, 560픽셀 표식 패널, BF16 및 per_id_json_v2 탐욕 디코딩을 사용했다. 모델 간 점수 일치는 반복 실행 안정성과 별도다. 파라미터 수와 리비전은 model_identity.csv에 있다. 시간에는 프레임 내 반복 생성이 포함되며 모델 다운로드와 초기화는 제외된다.')
# Paired tile change on identical images, separated from the between-method interaction.
o=df[(df.condition=='D')&(df.target=='localization')];a=df[(df.condition=='A')&(df.target=='localization')]
q=o.merge(a,on=['scene','frame','method'],suffixes=('_D','_A'));tile=[];interaction=[]
for m,g in q.groupby('method'):
    for metric in ['spearman','kendall','top10']:
        w=g.assign(difference=g[metric+'_D']-g[metric+'_A']);avg,lo,hi=ci(w,'difference')
        tile.append(dict(method=m,metric=metric,change=avg,lo95=lo,hi95=hi,n=w.difference.count()))
for metric in ['spearman','kendall','top10']:
    gaps=q.assign(d=q[metric+'_D']-q[metric+'_A']).pivot(index=['scene','frame'],columns='method',values='d')
    for x in ['gradient_shap','integrated_gradients','grad_cam']:
        for v in Q:
            if v not in gaps or x not in gaps:continue
            g=(gaps[x]-gaps[v]).rename('gap').reset_index();av,lo,hi=ci(g,'gap')
            interaction.append(dict(xai=x,vlm=v,metric=metric,delta_D=av,lo95=lo,hi95=hi,n=g.gap.count()))
table('block_control/tables/paired_oracle_comparison.csv',pd.DataFrame(tile));table('block_control/tables/tile_condition_interaction.csv',pd.DataFrame(interaction))
local=pd.concat([loc,loc[loc.condition=='A'].assign(condition=np.where(loc[loc.condition=='A'].inside,'B','C'))])
summ=local.groupby('condition').agg(count=('frame','count'),rmse_m=('error_m',lambda x:np.sqrt(np.mean(x**2))),median_m=('error_m','median'),failure_rate=('failed','mean')).reset_index()
table('block_control/tables/expanded_oracle_metrics.csv',st.merge(summ,on='condition'))
plt.bar(summ.condition,summ.rmse_m);plt.ylabel('Localization RMSE (m)');fig('block_control/figures/oracle_comparison.png')
doc('block_control/reports/EXPANDED_ORACLE_REPORT.md','# 지도 조건과 위치 오차\n\n'+summ.to_markdown(index=False,floatfmt='.3f')+'\n\nA 전체, B 정답 중심 포함, C 미포함, D 연구용 Oracle이다. seed 20261130. 기존 30장 유지 후 구간·선택 타일 포함 여부·원본 inlier 15개 기준으로 층화하였다. 영상 범위 중첩은 64m 정사각형과 기록된 회전을 이용한 명목 근사다. 좌표 왕복 오차와 위경도는 coordinate_audit.csv에 있다. 원 GeoTIFF tie point와 실제 지상 외곽선은 이 ZIP만으로 독립 검증할 수 없다. 동일 영상의 절대 변화와 상호작용은 별도 표로 제공한다.')
physical=loc[loc.condition=='A'].merge(loc[loc.condition=='D'],on=['scene','frame'],suffixes=('_A','_D'))
for col in ['error_m','failed']:
    w=physical.assign(difference=physical[col+'_D'].astype(float)-physical[col+'_A'].astype(float))
    avg,lo,hi=ci(w,'difference')
    tile.append(dict(method='LoMa',metric=col,change=avg,lo95=lo,hi95=hi,n=len(w)))
table('block_control/tables/paired_oracle_comparison.csv',pd.DataFrame(tile))
# Common cohort including the optional model, alongside the larger mandatory-method cohort.
optional=[]
for (cond,target),sub in df.groupby(['condition','target']):
    if Q[-1] not in set(sub.method):continue
    wanted=[k for k in METHODS if k in set(sub.method)]
    piv=sub.pivot(index='frame',columns='method',values='spearman')
    common=piv[wanted].dropna().index
    for m,g in sub[sub.frame.isin(common)].groupby('method'):
        for metric in ('spearman','kendall','top10'):
            avg,lo,hi=ci(g,metric)
            optional.append(dict(condition=cond,target=target,cohort='paired_including_8B',method=m,metric=metric,mean=avg,median=g[metric].median(),sd=g[metric].std(),lo95=lo,hi95=hi,n_valid=g[metric].count(),frames=len(g),scenes=g.scene.nunique(),n_target_frames=sub.frame.nunique(),method_unavailable_rate=1-sub[sub.method==m].frame.nunique()/sub.frame.nunique(),undefined_rate=g[metric].isna().mean()))
if optional:
    st=pd.concat([st,pd.DataFrame(optional)],ignore_index=True);table('tables/absolute_importance_metrics.csv',st)
