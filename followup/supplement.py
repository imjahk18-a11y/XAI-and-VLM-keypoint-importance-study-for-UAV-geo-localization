from lib import *
from itertools import combinations
from scipy.stats import spearmanr
coords=pd.read_csv(P/'block_control/tables/coordinate_audit.csv')
res=[]
for name,g in coords.groupby('scene'):
    lat=np.deg2rad(coords[coords.scene.str[:9]==name[:9]].lat.mean())
    mx=111412.84*np.cos(lat)-93.5*np.cos(3*lat)
    my=111132.92-559.82*np.cos(2*lat)+1.175*np.cos(4*lat)
    dx=g.map_x-g.map_x.iloc[0]-(g.lon-g.lon.iloc[0])*4*mx
    dy=g.map_y-g.map_y.iloc[0]+(g.lat-g.lat.iloc[0])*4*my
    res.append(dict(scene=name,n=len(g),max_relative_projection_error_px=np.hypot(dx,dy).max()))
table('block_control/tables/relative_projection_check.csv',pd.DataFrame(res))
audit=pd.read_csv(P/'results/vlm_model_completion.csv');score=pd.read_csv(F/'state/frame_ranks.csv')
scaled=pd.read_csv(P/'tables/vlm_scaling_comparison.csv');extra=[]
for cohort,group in scaled.groupby('cohort'):
    models=list(group.method.unique())
    ids=set.intersection(*[set(audit[audit.completed & (audit.model==m) & (audit.expected>0)].frame) for m in models])
    defined=score[(score.condition=='A')&(score.target=='localization')].pivot(index='frame',columns='method',values='spearman')
    ids &=set(defined[models].dropna().index)
    recs=[]
    for ident in sorted(ids):
        files=[P/'results'/m/(ident+'.json') for m in models]
        with np.load(P/'results/baseline'/(ident+'.npz')) as c:idx=np.flatnonzero(c['mask'])
        ranks={};scene=ident.rsplit('_k',1)[0]
        cp=F/'state/removal'/(ident+'.json')
        rem=load(cp)['data'] if cp.is_file() else []
        for m,file in zip(models,files):
            ratings=load(file)['ratings'];ranks[m]=np.array([ratings[str(i)]['importance'] for i in idx])
            reasons=[v['reason'].lower() for v in ratings.values()]
            marker=sum(any(word in reason for word in ('yellow dot','red dot','red marker','yellow marker','number label')) for reason in reasons)
            deletion=next((row[9] for row in rem if row[2:6]==['ransac',m,'top',0.3]),np.nan)
            recs.append(dict(model=m,frame=ident,scene=scene,marker_mention_rate=marker/max(len(reasons),1),deletion_m=deletion,
                             agreement=spearmanr(ranks[m],ranks[models[0]]).statistic if m!=models[0] else np.nan))
    d=pd.DataFrame(recs)
    if d.empty:continue
    for m,g in d.groupby('model'):
        aa=audit[audit.model==m];tried=aa[aa.attempted];done=aa[aa.completed]
        extra.append(dict(cohort=cohort,method=m,attempted=len(tried),completed=len(done),schema_success_rate=len(done)/max(len(tried),1),frames_with_id_retry=int((tried.id_errors>0).sum()),final_missing_ids=int(done.missing.sum()),marker_mention_rate=g.marker_mention_rate.mean(),rank_agreement_to_2B=g.agreement.mean(),top30_delta_m=g.deletion_m.mean(),top30_n=g.deletion_m.count()))
if extra:
    additional=pd.DataFrame(extra);scaled=scaled.drop(columns=additional.columns.difference(['method','cohort']),errors='ignore').merge(additional,on=['method','cohort'],how='left')
    table('tables/vlm_scaling_comparison.csv',scaled)
    path=P/'reports/VLM_SCALING_REPORT.md'
    doc(path,path.read_text().split('\n\n## 공통 영상 세부 분석')[0]+'\n\n## 공통 영상 세부 분석\n\n'+additional.to_markdown(index=False,floatfmt='.3f')+'\n\n표식 관련 어구를 언급한 근거 비율은 자동 진단 지표이며 환각률로 해석할 수 없다. 순위 일치는 같은 ID에서 2B와 비교했다. 모델 내 반복 프롬프트에 대한 안정성은 확정할 수 없다. 각 패널은 560×560, processor patch 16 및 merge 2이며 실제 토큰 수는 processor의 동적 크기 보정에 의존한다.')
# Cluster bootstrap physical summaries and retain the signed same-image Oracle difference.
loc=pd.read_csv(F/'state/localizations.csv')
orig=loc[loc.condition=='A']
combined=pd.concat([loc,orig.assign(condition=np.where(orig.inside,'B','C'))])
physical=[]
for condition,g in combined.groupby('condition'):
    clusters=[part[['error_m','failed']].to_numpy(float) for _,part in g.groupby('scene')]
    def measure(a):return [np.sqrt(np.mean(a[:,0]**2)),np.median(a[:,0]),a[:,1].mean()]
    random=np.random.default_rng(20261130)
    bs=np.array([measure(np.concatenate([clusters[k] for k in ix])) for ix in random.integers(len(clusters),size=(1000,len(clusters)))])
    values=measure(np.concatenate(clusters))
    for j,key in enumerate(['rmse_m','median_m','failure_rate']):
        lo,hi=np.quantile(bs[:,j],[.025,.975]);physical.append([condition,key,len(g),len(clusters),values[j],lo,hi])
physical=pd.DataFrame(physical,columns=['condition','measure','frames','scenes','value','lo95','hi95'])
table('block_control/tables/localization_condition_ci.csv',physical)
paired=orig.merge(loc[loc.condition=='D'],on=['frame','scene'],suffixes=('_A','_D'))
pairfile=P/'block_control/tables/paired_oracle_comparison.csv'
pairs=pd.read_csv(pairfile);pairs=pairs[pairs.method!='LoMa']
add=[]
for col in ['error_m','failed']:
    w=paired.assign(diff=paired[col+'_D'].astype(float)-paired[col+'_A'].astype(float))
    avg,lo,hi=ci(w,'diff');add.append(dict(method='LoMa',metric=col,change=avg,lo95=lo,hi95=hi,n=len(w)))
table(pairfile,pd.concat([pairs,pd.DataFrame(add)],ignore_index=True))
geo=read_geo=pd.read_csv(P/'tables/paired_method_comparison.csv')
geo=geo[(geo.condition=='A')&(geo.target=='localization')&geo.method1.isin(['confidence','leverage'])&geo.method2.isin(['grad_cam','gradient_shap','integrated_gradients',*Q])]
path=P/'reports/GEOMETRIC_BASELINE_REPORT.md'
doc(path,path.read_text().split('\n\n## 공통 영상의 효과')[0]+'\n\n## 공통 영상의 효과\n\n'+geo[['method1','method2','mean_diff','lo95','hi95','n','p_holm']].to_markdown(index=False,floatfmt='.3f')+f'\n\n표에서 차이의 부호는 기준선에서 해당 방법을 뺀 값이다. 이 대비 중 장면별 검정의 Holm 보정 p<0.05를 만족한 비교는 {(geo.p_holm<.05).sum()}개였다. 비유의 결과만으로 동등성을 주장할 수 없다.')
case_dir=P/'results/failure_cases'
observed=[]
for name in 'ABCDEF':
    path=case_dir/(name+'.json')
    if not path.exists():continue
    d=load(path);i=d['feature_id'];r=(coords[coords.frame==d['frame']]).iloc[0]
    reasons={}
    for m in Q:
        file=P/'results'/m/(d['frame']+'.json')
        if file.is_file():reasons[m]=load(file)['ratings'][str(i)]['reason']
    observed.append(dict(category=name,frame=d['frame'],id=i,inside=bool(r.center_inside),inliers=sum(d['inlier']),angle=d['angle'],nominal_overlap=r.nominal_overlap,delta_m=d['delta_m'],qwen2_reason=reasons.get(Q[0]),qwen4_reason=reasons.get(Q[1])))
if observed:
    obs=pd.DataFrame(observed);table('tables/failure_case_observations.csv',obs)
    path=P/'reports/FAILURE_CASE_ANALYSIS.md'
    text=path.read_text().split('\n\n## 대표 영상 판독')[0]+'\n\n## 대표 영상 판독\n\n'+obs.to_markdown(index=False,floatfmt='.3f')
    text+='\n\nE의 visloc_11_s01_k007 (#31)에는 마른 골짜기처럼 보이는 곡선 구조와 334개 inlier가 보인다. 2B와 4B가 모두 노란 표식을 언급했다. 개별점 제거는 오차를 약 0.01 m 줄였다. 지형의 정확한 유형은 확인할 수 없다. F의 visloc_04_s05_k002 (#6)에서는 도로와 직선 경계가 양쪽 영상에 보이며 7개 inlier가 남았다. 정답은 선택 블록 밖이고 오차는 622.12 m에서 623.15 m로 변했다. 도로의 시각적 유사성이 지리적 일치를 보증하지 않는 사례다. 차량 이동·계절 변화·그림자의 인과 효과는 단일 프레임으로 확인할 수 없다.'
    doc(path,text)
path=P/'block_control/reports/EXPANDED_ORACLE_REPORT.md'
doc(path,path.read_text().split('\n\n## 위치 추정량의 불확실성')[0]+'\n\n## 위치 추정량의 불확실성\n\n'+physical.to_markdown(index=False,floatfmt='.3f')+f'\n\n비행 평균 위도와 원본 축척식을 적용한 동일 장면 내부 좌표차의 최대 잔차는 {max(v["max_relative_projection_error_px"] for v in res):.3f} px였다. 지도 중심 포함률은 {coords.center_inside.mean():.1%}, 명목 촬영 영역의 일부라도 겹친 비율은 {(coords.nominal_overlap>0).mean():.1%}였다. 상대 좌표 검사로 절대 좌표 등록 편향을 식별할 수는 없다.')
repeat=[]
for row in allrows(E):
    ident=frame_id(row);ep=E/'results/baseline'/(ident+'.npz')
    if not ep.exists():continue
    with np.load(ep) as u,np.load(P/'results/baseline'/(ident+'.npz')) as v:
        if not all(np.array_equal(u[k],v[k]) for k in ['angle','block','id','p','q','mask']):continue
        inliers=np.flatnonzero(u['mask'])
    for m in Q:
        paths=[root/'results'/m/(ident+'.json') for root in (P,E)]
        if not all(p.exists() for p in paths) or paths[0].samefile(paths[1]):continue
        a,b=[load(p)['ratings'] for p in paths]
        if not all(str(i) in a and str(i) in b for i in inliers):continue
        aa,bb=[np.array([d[str(i)]['importance'] for i in inliers]) for d in (a,b)]
        if not len(aa):continue
        repeat.append(dict(model=m,scene=row['set'],frame=ident,n=len(aa),equal_rate=np.mean(aa==bb),rho=spearmanr(aa,bb).statistic if np.ptp(aa) and np.ptp(bb) else np.nan))
reps=pd.DataFrame(repeat,columns=['model','scene','frame','n','equal_rate','rho']);table('tables/vlm_identical_input_repeats.csv',reps)
if len(reps):
    rr=[]
    for m,g in reps.groupby('model'):
        value,lo,hi=ci(g,'rho');rr.append(dict(method=m,repeat_frames=len(g),repeat_rank_valid=g.rho.count(),repeat_rho=value,repeat_lo95=lo,repeat_hi95=hi,repeat_equal=g.equal_rate.mean()))
    summary=pd.DataFrame(rr);path=P/'tables/vlm_scaling_comparison.csv';d=pd.read_csv(path)
    d=d.drop(columns=[k for k in d if k.startswith('repeat_')]).merge(summary,on='method',how='left');table(path,d)
    path=P/'reports/VLM_SCALING_REPORT.md'
    doc(path,path.read_text().split('\n\n## 동일 입력 재측정')[0]+'\n\n## 동일 입력 재측정\n\n'+summary.to_markdown(index=False,floatfmt='.3f')+'\n\n원본과 Oracle의 입력 블록·회전·점좌표·inlier·ID가 모두 같고 결과 파일이 서로 다른 경우만 사용했다. 프롬프트 변경에 대한 강건성은 별도 실험이 필요하다.')
