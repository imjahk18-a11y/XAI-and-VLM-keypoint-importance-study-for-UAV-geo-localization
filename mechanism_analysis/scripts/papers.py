from measure import *
from lib import doc,table,fig,clock_time
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
T=M/'tables';R=M/'reports'
def read(n):return pd.read_csv(T/(n+'.csv'))
def pick(name,**kwargs):
    d=read(name)
    for key,val in kwargs.items():d=d[d[key]==val]
    return d
def one(name,**k):return pick(name,condition='A',**k).iloc[0]
def estimate(r):return f"{r['mean']:.4f} [{r.lo95:.4f}, {r.hi95:.4f}], n={int(r.n)}"
def ci_plot(d,x,label,name):
    d=d.dropna(subset=['mean']).copy()
    plt.figure(figsize=(9,4.8))
    pos=np.arange(len(d));plt.errorbar(pos,d['mean'],yerr=np.array([abs(d['mean']-d.lo95),abs(d.hi95-d['mean'])]),fmt='o')
    plt.axhline(0,color='.6',linewidth=.6);plt.xticks(pos,[str(z) for z in d[x]],rotation=38,ha='right');plt.ylabel(label);fig(M/'figures'/name)
def append(p,heading,body):doc(p,p.read_text().split('\n\n## '+heading)[0]+'\n\n## '+heading+'\n\n'+body)
def main():
    hypotheses=[
    ('H1','Target mismatch',one('mechanism_summary',method='integrated_gradients',contrast='matching_minus_signed'),'Matching minus localization Spearman (IG)','PARTIALLY_SUPPORTED'),
    ('H2','Geometric verification',one('inlier_set_stability',measure='rho_reselection_abs'),'Association of inlier-set turnover with absolute error change','PARTIALLY_SUPPORTED'),
    ('H3','Spatial redundancy',one('redundancy_utility_relationship',method='integrated_gradients',feature='neighbors_010',measure='rho_abs'),'Density within 0.10 query widths vs absolute utility','INCONCLUSIVE'),
    ('H4','Non-additivity',one('pairwise_interaction',pair_type='random',measure='absolute'),'Mean absolute pair interaction (m)','SUPPORTED'),
    ('H5','Score resolution',one('xai_score_quantization_control',method='integrated_gradients',levels=5,measure='paired_change'),'Five-bin minus continuous IG Spearman','PARTIALLY_SUPPORTED'),
    ('H6','Metric sensitivity',one('mechanism_summary',method='integrated_gradients',contrast='displacement_minus_signed'),'Displacement minus signed utility Spearman (IG)','PARTIALLY_SUPPORTED')]
    rows=[]
    for h,name,r,estimand,state in hypotheses:
        if h in ('H1','H2','H4','H6') and r.lo95<=0<=r.hi95:state='INCONCLUSIVE'
        if h=='H3' and r.hi95<0:state='PARTIALLY_SUPPORTED'
        rows.append(dict(hypothesis=h,description=name,estimand=estimand,status=state,effect=r['mean'],lo95=r.lo95,hi95=r.hi95,n=int(r.n)))
    hs=pd.DataFrame(rows);table(T/'hypothesis_evaluation.csv',hs)
    def a(name,**kw):return pick(name,condition='A',**kw)
    plots=[
    ('alternative_utility_metrics',dict(method='integrated_gradients',measure='rho'),'target','IG, mean within-frame Spearman','utility_metric_comparison'),
    ('alternative_utility_metrics',dict(method='occlusion',measure='rho'),'target','Descriptor masking vs target (Spearman)','matching_vs_localization_utility'),
    ('geometric_stage_comparison',dict(method='integrated_gradients',measure='rho'),'mode','IG vs deletion utility (Spearman)','fixed_vs_robust_reestimation'),
    ('inlier_set_stability',dict(measure='rho_reselection_abs'),'condition','Turnover vs absolute utility (Spearman)','inlier_change_vs_localization_utility'),
    ('redundancy_utility_relationship',dict(method='integrated_gradients',measure='rho_abs'),'feature','Redundancy vs absolute utility (Spearman)','feature_density_vs_utility'),
    ('redundancy_utility_relationship',dict(method='integrated_gradients',measure='rho_rank_error'),'feature','Redundancy vs absolute IG rank error','redundancy_vs_attribution_error'),
    ('group_interaction',dict(method='integrated_gradients',measure='absolute'),'fraction','Absolute group interaction (m)','group_size_vs_interaction'),
    ('paired_group_removal_comparison',dict(control='random'),'method','Top 30% minus random removal (m)','top_vs_bottom_vs_random'),
    ('vlm_score_resolution',dict(method=Q[2]),'measure','Qwen8B frame mean fraction','vlm_score_distribution'),
    ('xai_score_quantization_control',dict(method='integrated_gradients',measure='rho'),'levels','IG vs utility (Spearman); 0 = continuous','score_resolution_control')]
    for src,kw,x,label,name in plots:
        d=a(src,**kw)
        if name=='vlm_score_distribution':d=d[d.measure.str.startswith('score_')]
        ci_plot(d,x,label,name)
    model=pd.read_pickle(M/'state/models.pkl').query("condition=='A'");plt.scatter(model.tie_rate,model.rho,s=4,alpha=.25);plt.xlabel('Probability of equal Qwen2B ratings');plt.ylabel('Spearman vs signed utility');fig(M/'figures/tie_rate_vs_correlation')
    scatter=pd.read_pickle(M/'state/scatter.pkl')
    plt.scatter(scatter.individual_sum,scatter.joint,s=3,alpha=.1);plt.xscale('symlog');plt.yscale('symlog');plt.xlabel('Sum of individual utilities (m)');plt.ylabel('Joint deletion utility (m)');fig(M/'figures/individual_vs_joint_utility')
    residual=[]
    for p in (M/'evaluation/A').glob('*.gz'):
        with gzip.open(p,'rb') as f:piece=pickle.load(f)
        residual.extend(r['signed'] for r in piece.get('pairwise_interaction',[]) if r['pair_type']=='random')
    plt.hist(np.arcsinh(residual),bins=25);plt.xlabel('asinh(frame mean signed pair interaction / 1 m)');plt.ylabel('Frames');fig(M/'figures/interaction_distribution')
    d=read('multivariable_analysis').query("condition=='A'").rename(columns={'beta':'mean'});ci_plot(d,'predictor','Standardized predictor coefficient','attribution_discrepancy_factors')
    ci_plot(hs.query("hypothesis in ['H1','H2','H3','H5','H6']").rename(columns={'effect':'mean'}),'hypothesis','Rank-based effect (see estimands in table)','mechanism_effect_summary')
    ig=one('paired_group_removal_comparison',method='integrated_gradients',control='random')
    joint=one('group_interaction',method='integrated_gradients',fraction=.3,measure='residual')
    match=one('matching_localization_relationship',measure='rho')
    tie=a('vlm_tie_analysis',measure='tie_rate')[['method','mean','lo95','hi95','n']]
    causes=pick('undefined_correlation_causes',condition='A')
    valid=read('metric_validation');st=read('reestimation_stability')
    coef=d[['predictor','mean','lo95','hi95','held_out_r2']]
    tab=hs.to_markdown(index=False,floatfmt='.4f')
    kr=f'IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 {estimate(hypotheses[0][2])}였다. 매칭 효용 자체와 위치 효용의 상관은 {estimate(match)}였다. 30% 제거에서 IG−무작위 오차 변화는 {estimate(ig)} m (Holm p={ig.holm:.3g})였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.'
    en=f'The paired excess of IG correlation with matching over signed localization utility was {estimate(hypotheses[0][2])}. Matching utility correlated with localization utility at {estimate(match)}. The paired IG-minus-random difference for 30% deletion was {estimate(ig)} m (Holm p={ig.holm:.3g}).'
    limitations='고정된 데이터·매처·프롬프트의 탐색적 사후 분석이다. 장면 내 대응점을 독립 표본으로 세지 않았다. 부호 있는 오차 차이는 방향에 의존한다. 거리의 비선형성·재적합·중복 정보가 동시에 작용하므로 상호작용의 부호만으로 원인을 나눌 수 없다. Oracle 표본과 원자료 절대 위치 등록, 드문 큰 오차, 점수 상수로 인한 결측이 일반화를 제한한다.'
    methods='동일 프레임 내 상관을 구한 뒤 장면을 2,000회 복원 추출했다. 표의 n은 측정 가능한 프레임 수다. 기존 부호 있는 단일점 개입을 유지하고 절대 변화, 중심 변위, 다섯 공통점의 투영 변화를 보조 기준으로 추가했다. 미계산 위치는 블록 중심 대체 및 실패로 집계했다. 50m 추가 패널티 민감도도 비교했다. 자기 occlusion 비교는 정의상 일치한다.'
    sections=[
    ('TARGET_MISMATCH_REPORT',kr+'\n\n'+a('alternative_utility_metrics',method='integrated_gradients',measure='rho').to_markdown(index=False,floatfmt='.4f')),
    ('GEOMETRIC_VERIFICATION_REPORT','고정 최소제곱·원본 inlier만의 robust·전체 후보 robust를 구분했다. inlier-only 조건은 짝지은 200장에 한정되므로 전체 평균 차이 대신 동일 영상에서 계산한 표를 해석해야 한다.\n\n'+a('mechanism_summary',method='integrated_gradients').to_markdown(index=False,floatfmt='.4f')),
    ('FEATURE_REDUNDANCY_REPORT','UAV·지도 descriptor의 최근접 cosine 및 0.8 초과 이웃, 공간 반경 .05/.10/.20, k=3/5를 비교했다. 군집은 연결성분이다. 기하 제약 유사성은 정규화 설계 행의 내적에 기반한 대리지표다.\n\n'+a('redundancy_utility_relationship',method='integrated_gradients',measure='rho_abs').to_markdown(index=False,floatfmt='.4f')),
    ('FEATURE_INTERACTION_REPORT',f'IG 30% 그룹의 실제 결합 효용과 단일점 합의 부호 있는 차이는 {estimate(joint)} m였다. 최대 96개 쌍을 유형별로 추출하고 중복 계산은 재사용했다. 원래 블록과 Oracle에서 같은 200개 입력을 선택했다. 사후 순위는 배포용이 아니다.\n\n'+a('pairwise_interaction',measure='absolute').to_markdown(index=False,floatfmt='.4f')),
    ('VLM_RESOLUTION_REPORT','동점률은 서로 다른 두 inlier가 같은 점수를 가질 확률이다. 상수 점수는 rho 결측으로 유지한다. 프레임 내 중간순위 백분위를 등폭 2/3/5/10 구간으로 나누어 기존 동점을 보존했다. 무작위 순서와 30회 점수 재배열은 동점 민감도 통제다.\n\n'+tie.to_markdown(index=False,floatfmt='.4f')+'\n\n'+causes.to_markdown(index=False)),
    ('MECHANISM_ANALYSIS_REPORT','2B 프레임 상관을 표준화한 설명변수로 회귀했다. 장면 군집 표준오차와 장면 분리 5분할 검증 R²를 보고한다. 회귀계수는 인과효과를 식별하지 않는다.\n\n'+coef.to_markdown(index=False,floatfmt='.4f'))]
    for title,body in sections:doc(R/(title+'.md'),'# '+title.replace('_',' ')+'\n\n'+body)
    literature=[
    ('barath2020','MAGSAC++, a Fast, Reliable and Accurate Robust Estimator','Daniel Barath and Jana Noskova and Maksym Ivashechkin and Jiri Matas',2020,'CVPR','https://openaccess.thecvf.com/content_CVPR_2020/html/Barath_MAGSAC_a_Fast_Reliable_and_Accurate_Robust_Estimator_CVPR_2020_paper.html','합의집합 재선택과 모델 재추정의 근거'),
    ('covert2021','Explaining by Removing: A Unified Framework for Model Explanation','Ian Covert and Scott Lundberg and Su-In Lee',2021,'JMLR','https://jmlr.org/papers/v22/20-1316.html','제거 개입과 설명 대상의 선택에 따라 추정량이 달라짐'),
    ('sundararajan2020interaction','The Shapley Taylor Interaction Index','Mukund Sundararajan and Kedar Dhamdhere and Ashish Agarwal',2020,'ICML','https://proceedings.mlr.press/v119/sundararajan20a.html','집합 효과의 고차 분해. 여기서는 전체 coalition 평균 대신 원래 집합에서 유한 차이를 측정')]
    bib=(P/'references.bib').read_text()
    for k,t,au,y,venue,url,_ in literature:
        if '{'+k+',' not in bib:bib+='\n@misc{'+k+',\n title={'+t+'}, author={'+au+'}, year={'+str(y)+'}, howpublished={'+venue+'}, url={'+url+'}\n}\n'
    doc(P/'references.bib',bib)
    lit='\n\n'.join(f'- {au} ({y}). {note}. [{t}]({url})' for _,t,au,y,_,url,note in literature)
    doc(R/'RELATED_WORK_EXTENSION.md','# 추가 선행 연구\n\n'+lit)
    doc(R/'NOVELTY_EXTENSION.md','# 신규성 범위\n\n제거 기반 귀속과 비가산 상호작용, robust 합의 추정은 선행 방법이다. 여기서 새로 측정한 것은 동일한 UAV 대응점에 대한 매칭 및 미터 오차 목적의 분리, 동일 후보 robust 통제, 짝지은 Oracle 블록의 비가산성이다. 일반적 최초성은 검증하지 않았다.')
    for name,body in [('FINAL_MECHANISM_REPORT',kr+'\n\n'+tab+'\n\n'+methods+'\n\n'+limitations),('RESEARCH_FINDINGS',kr+'\n\n'+tab),('HYPOTHESIS_EVALUATION',tab),('LIMITATIONS',limitations),('REPRODUCIBILITY',methods+'\n\n분석 seed 20261201. 기존 층화 Oracle 명단의 첫 30장을 파일럿, 전체 200장을 쌍/그룹 개입에 사용했다. 나머지 프레임도 단일점 계산에 포함했다. scripts/measure.py, aggregate.py, papers.py 순서로 실행된다. run_autonomous.sh는 중복 세션을 차단하며 resume_pipeline.sh는 이미 저장한 프레임을 건너뛴다.'),('RESOURCE_USAGE','CPU 작업자 최대 4개, BLAS 1스레드. 신규 GPU 추론 0회. 파일럿 및 전체 단계 시간(초, 재시도 시 마지막 시도)은 '+str(load(M/'state/pilot_timing.json'))+' / '+str(load(M/'state/frames_timing.json'))+'.'),('ERROR_REPORT','디스크 사용량 집계 중 원자적 임시 파일명 변경, 집계 코드의 산점도 입력 변수 충돌을 수정했다. 완료한 프레임은 체크포인트에서 재사용했다. 미정의 상관은 결측으로 유지했다.')]:doc(R/(name+'.md'),'# '+name.replace('_',' ')+'\n\n'+body)
    for lang,body in [('KR',kr),('EN',en)]:
        base=(P/f'reports/PAPER_DRAFT_{lang}.md').read_text()
        title='특징점 중요도와 UAV 영상 위치 기여도의 불일치 분석' if lang=='KR' else 'Analyzing the Discrepancy Between Keypoint Importance and Localization Utility in UAV Visual Geo-Localization'
        base='# '+title+'\n\n'+body+'\n\n'+base.split('\n',1)[1].lstrip()
        pos=base.index('## 6.');end=base[pos:]
        import re
        end=re.sub(r'## ([6-9])\.',lambda m:'## '+str(int(m[1])+3)+'.',end)
        extra=('동일 영상에서 개별점 제거, 고정 inlier 재적합, 전체 후보·inlier 전용 robust 재추정을 비교했다. 쌍 개입은 원본과 Oracle의 같은 200장을 사용했다. 동일점 점수 동률과 5구간 양자화를 평가했다.' if lang=='KR' else 'Within frames we compared fixed-inlier refits with robust fits on all candidates and on the original inliers. Pair and group interventions used the same 200 original and Oracle images. Quantization controls pooled midranks into equal-width percentile bins. Intervals resample scenes 2,000 times. The hypotheses are exploratory.')
        article=base[:pos]+'## 6. Comparative evaluation\n\n'+body+'\n\n## 7. Mechanistic analysis\n\n'+extra+'\n\n'+tab+'\n\n## 8. Redundancy and interaction\n\n'+f'IG 30% joint minus individual sum (m): {estimate(joint)}. '+('오차 거리의 비선형성도 잔차에 기여할 수 있다.' if lang=='KR' else 'Distance nonlinearity also contributes to non-additivity. These interventions do not establish a unique underlying cause.')+'\n\n'+end
        doc(P/f'reports/PAPER_DRAFT_{lang}_V2.md',article+'\n\n'+'\n\n'.join(f'- {au} ({y}). [{t}]({url})' for _,t,au,y,_,url,_ in literature))
    for path in [P/'README.md',P/'reports/FINAL_REPORT.md']:
        append(path,'Mechanism Analysis',en+'\n\n'+extra+'\n\n[Mechanistic analysis and limitations]('+('' if path.parent==P else '../')+'mechanism_analysis/reports/FINAL_MECHANISM_REPORT.md)')
    doc(R/'RESEARCH_CHECKLIST.md','# 후속 연구 체크리스트\n\n실험 0~6, 블록 조건 비교, 통계, 그래프, 문헌, V2 원고, README: COMPLETED. Git 결과는 GIT_PUBLICATION_REPORT.md와 state/FINALIZATION_STATUS.json에 기록한다.')
if __name__=='__main__':
    main()
    from report_details import write
    write()
