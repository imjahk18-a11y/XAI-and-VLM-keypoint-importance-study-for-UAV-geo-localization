from lib import *
import os
def read(n):return pd.read_csv(P/n)
def md(g):return g.to_markdown(index=False,floatfmt='.3f')
def optional(path,where,cols):
    if not (P/path).exists():return 'Pending.'
    x=read(path)
    return md(x.query(where)[cols] if where else x[cols])
import runpy
runpy.run_path(str(F/'supplement.py'))
s=read('tables/absolute_importance_metrics.csv');loc=read('followup/state/localizations.csv');audit=read('results/vlm_model_completion.csv')
primary=loc[loc.condition=='A'];oracle=loc[loc.condition=='D'];N=len(primary)
q4=int(audit.loc[audit.model==Q[1],'completed'].sum());n8=int(audit.loc[audit.model==Q[2],'completed'].sum());n=len(oracle)
total=load(P/'state/progress.json')
pairs=read('tables/paired_method_comparison.csv')
sel=s.query("condition=='A' and cohort=='all' and metric=='spearman'")
effects=pairs.query("condition=='A' and target=='localization' and method1 in ['confidence','grad_cam','integrated_gradients'] and method2 in @Q")
r=primary.groupby('inside').agg(n=('frame','size'),rmse_m=('error_m',lambda y:np.sqrt(np.mean(y*y))),median_m=('error_m','median'),failure_rate=('failed','mean')).reset_index()
ranktable=md(sel[['target','method','mean','lo95','hi95','n_valid']]);pt=md(effects[['method1','method2','mean_diff','lo95','hi95','n','p_holm']])
scale=md(read('tables/vlm_scaling_comparison.csv'));cond=md(r)
inter=optional('block_control/tables/tile_condition_interaction.csv',"metric=='spearman'",['xai','vlm','delta_D','lo95','hi95','n'])
rem=optional('tables/feature_ablation_metrics.csv',"mode=='ransac' and fraction==0.3",['method','direction','n','delta_m','lo95','hi95','failure_rate'])
cases=optional('tables/failure_case_categories.csv','',['category','matches','frames','frame_share','lo95','hi95'])
rho=sel.query("target=='localization' and method==@Q[0]").iloc[0]
now=clock_time()
stage=lambda name:load(F/f'state/stage_{name}.json')['status'] if (F/f'state/stage_{name}.json').exists() else 'PENDING'
end=(F/'state/oracle_done.json').exists() and total['state']!='RUNNING' and total['stages'].get('final_report',{}).get('status')=='COMPLETED'
title='최종 집계' if end else '중간 집계'
def section(name,body):return '\n\n## '+name+'\n\n'+body
kr=f'# UAV 단일 영상 위치 추정에서 특징점 중요도는 위치 오차를 얼마나 예측하는가?\n\n{title} · {now}\n\n**초록**  {N}장의 UAV 영상에서 같은 LoMa 대응점에 대한 XAI·VLM·기하 점수를 비교했다. Qwen2B의 프레임 평균 위치 기여도 Spearman ρ는 {rho["mean"]:.3f} (95% CI {rho.lo95:.3f}~{rho.hi95:.3f}, n={rho.n_valid})였다. 정답 중심 포함 여부에 따라 원본 위치 RMSE가 {r.iloc[1].rmse_m:.1f} m와 {r.iloc[0].rmse_m:.1f} m로 달랐다.'
en=f'# Can point importance predict UAV image localization error?\n\n{"Final aggregation" if end else "Interim aggregation"} · {now}\n\n**Abstract**  We evaluated explanation and geometric rankings on the same LoMa correspondences in {N} UAV frames. Qwen2B achieved mean within-frame Spearman correlation {rho["mean"]:.3f} (95% CI {rho.lo95:.3f} to {rho.hi95:.3f}, n={rho.n_valid}) with the error change after point deletion. Localization RMSE was {r.iloc[1].rmse_m:.1f} m for frames with the annotated center inside the selected tile and {r.iloc[0].rmse_m:.1f} m otherwise.'
for ko,english,body,eng in [
('1. 서론','1. Introduction','GPS가 제한된 조건에서는 영상으로 위치를 추정할 수 있다. 대응점이 매칭 점수와 최종 위치 계산에서 수행하는 역할을 구분하기 위해 두 가지 반사실적 평가 기준을 적용했다.','Visual localization can supply position evidence when GPS is unavailable. A descriptor that strongly influences matching may have little influence on the projected query center. We examine these quantities separately.'),
('2. 관련 연구','2. Related work','GLEAM과 SkyLink는 교차 시점 영상 관계를 설명하거나 검색 결과를 재정렬한다. Grad-ECLIP은 영상·텍스트 유사도를 설명한다. Max-logDet 특징 선택은 자세 최적화 조건을 고려한다. 본 실험에서는 개별 대응점의 중요도와 미터 오차 변화를 같은 영상에서 측정한다.','GLEAM explains cross-view matches, SkyLink reranks retrieved candidates, and Grad-ECLIP attributes image–text similarity. Geometric feature selection studies the conditioning of pose optimization. We test scores assigned to individual matched points against physical error. Bibliographic records and scope are in references.bib and tables/related_work_comparison.csv.'),
('3. 방법','3. Methods','SIFT 후보 블록 최대 3개에서 고정 LoMa-B, 4방향 회전, MAGSAC++ 및 중심 투영을 수행했다. 매칭 효용은 descriptor 쌍을 영벡터로 교체한 점수 감소, 위치 효용은 원본 inlier 한 개를 제거하고 재추정한 부호 있는 오차 변화다. Occlusion의 자기비교는 정의상 일치한다. Grad-CAM은 후속 실험에서 복구한 매칭 점수 기울기를 사용했다. Oracle만 정답 위치로 블록을 선택했다.','We used up to three SIFT-proposed tiles, frozen LoMa-B, four rotations, MAGSAC++ and homography center projection. Descriptor-pair zeroing measures matching score change. Deleting a baseline inlier and refitting estimates signed change in position error. Occlusion evaluated against its own perturbation is a positive control. Grad-CAM uses the restored matching-score gradient. Only the Oracle selector reads ground truth.'),
('4. 실험 조건','4. Experimental setup',f'92개 구간, 고정 분할 {N}장. 평가 기준 좌표는 미터당 4픽셀이다. RTX A6000 한 장에서 BF16 모델을 평가했다. IG 16단계, GradientSHAP 16회, 동일 패널의 정수 0~4 중요도, 30개 무작위 순위를 사용했다. 장면 bootstrap 1,000회, 장면별 짝검정과 Holm 보정을 사용했다. 전체 유효 표본과 방법 공통 표본을 별도 제공한다.',f'The evaluation covers {N} frames in 92 segments at four map pixels per meter. We used a single RTX A6000, 16 IG integration steps, 16 GradientSHAP samples, 0–4 VLM ratings, 30 random rankings and 1,000 segment bootstrap replicates. Paired scene signed-rank tests use Holm adjustment. Undefined correlations and unequal method coverage are retained in the CSV.'),
('5. 결과','5. Results',f'검증된 4B 출력 {q4}/{N}, 8B {n8}/{N}, Oracle 제거 평가 {n}/200. 표에서 mean은 프레임 내 부호 있는 순위 상관의 평균이다.',f'Validated outputs include {q4}/{N} for 4B, {n8}/{N} for 8B and {n}/200 Oracle frames with ablation. Means summarize signed within-frame rank correlations.'),
('6. 논의','6. Discussion','블록 선택 오류와 원래 위치 오차 사이의 연관이 크다. XAI와 VLM의 조건별 상대 차이는 같은 영상의 이중 차이와 신뢰구간으로 평가했다. 전체 영상에서 관찰된 작은 상관만으로 기하 기준을 대체하거나 VLM이 XAI를 보완한다고 보기 어렵다. 크기별 비교는 공통 프레임 표와 처리 비용을 함께 읽어야 한다.','Tile selection is strongly associated with absolute localization error. The paired interaction estimates how rankings change with the tile on the same frame. Small associations alone do not establish improvements over geometric controls, complementarity or equivalence. Scaling comparisons require common-frame estimates and costs.'),
('7. 한계','7. Limitations','단일 시스템, 지도 후보 검색 조건, 한 프롬프트와 지역 영상에 한정된다. 단일점 제거는 다중점 상호작용, 재추정의 불연속성, 실패 대체값에 민감하다. 위치 정답으로 고른 Oracle은 연구용이다. 연속 항법과 원지도 절대 좌표 교정은 평가할 수 없다.','Inference is conditional on one matcher, retrieval rule, prompt and dataset. Deletion interacts with other points and robust refitting. Tile-center fallback affects failed estimates. The Oracle is an experimental control. Temporal navigation and independent absolute map registration cannot be evaluated.'),
('8. 결론','8. Conclusion','매칭 점수 설명은 위치 기여도의 대리 지표로 별도 검증해야 한다. 정답 블록 포함률, 공통 표본, 측정 실패 및 짝지은 효과를 함께 보고해야 이 자료의 방법 비교를 해석할 수 있다.','Matching-score explanations require independent validation as localization-utility estimates. Reporting tile coverage, common samples, failures and paired effects makes the interpretation conditional on the actual retrieval setting.')]:
    kr+=section(ko,body);en+=section(english,eng)
    if ko.startswith('5.'):
        for k,e,t in [('절대 상관','Absolute correlations',ranktable),('짝지은 방법 차이','Paired differences',pt),('블록 포함 조건','Tile containment',cond),('Oracle 상호작용','Paired tile interactions',inter),('모델 크기와 비용','Model size and cost',scale),('30% 제거','30% deletion',rem),('실패 유형','Failure categories',cases)]:
            kr+='\n\n### '+k+'\n\n'+t;en+='\n\n### '+e+'\n\n'+t
doc('reports/PAPER_DRAFT_KR.md',kr);doc('reports/PAPER_DRAFT_EN.md',en)
doc('reports/FINAL_REPORT.md',kr+'\n\n세부 자료는 tables/absolute_importance_metrics.csv, tables/paired_method_comparison.csv, results/failure_cases, block_control/tables 및 reports/RESEARCH_CHECKLIST.md에서 확인할 수 있다.')
doc('reports/RESEARCH_CONTRIBUTIONS.md','# 실험 기여\n\n동일 대응점의 매칭 점수 변화와 위치 오차 변화를 독립적으로 평가했다. 정답 블록 포함과 Oracle 선택을 구분하고, 장면 단위 불확실성과 공통 유효 표본을 보고했다. 관찰된 차이는 고정한 데이터와 모델에 조건부다. 우월성·최초성·배포 성능을 일반화할 근거는 제한적이다.')
for name,body in [('LIMITATIONS','Oracle 증강은 고정된 기존 30장을 포함한 층화 표본이다. 탐색적 사례와 위치 오차 대체값은 민감도 분석 대상으로 삼았다. 의미 환각의 전체 발생률과 동일 모델의 반복 프롬프트 안정성은 측정되지 않았다.'),('REPRODUCIBILITY','followup/sample.py의 seed 20261130과 expanded/results/oracle_inputs.json의 순서를 사용한다. 모델과 해시는 tables/model_identity.csv에 기록했다. followup/runner.py의 oracle·analysis 창이 각 단계 결과를 원자적으로 저장한다. scene bootstrap 1,000회, 삭제 순위 30회다. tables/absolute_importance_metrics.csv는 원본 results/ablation_full와 block_control/expanded/results/ablation_full에서 재생성할 수 있다.')]:
    path=P/f'reports/{name}.md';old=path.read_text().split('\n\n## 후속 실험')[0];doc(path,old+'\n\n## 후속 실험\n\n'+body)
checks=[
('Qwen4B',q4==N,f'{q4}/{N}','results/vlm_model_completion.csv'),
('절대 상관',len(sel)>0,f'{len(s)} 집계행','tables/absolute_importance_metrics.csv'),
('기하 기준',{'confidence','random','leverage','spatial_distribution'}<=set(sel.method),'5개 기준','tables/geometric_baseline_comparison.csv'),
('Oracle 확대',n>=200 and stage('cam200')=='COMPLETED' and len(list((E/'results'/Q[1]).glob('visloc_*.json')))>=200,f'{n}/200 (최소 100)','block_control/tables/expanded_oracle_metrics.csv'),
('모델 크기',q4==N and (n8==N or (end and n8>=100)),'8B '+str(n8),'tables/vlm_scaling_comparison.csv'),
('특징점 제거',(P/'block_control/tables/condition_removal.csv').exists(),'원본·Oracle 자동 갱신','tables/feature_ablation_metrics.csv'),
('실패 사례',(P/'figures/failure_case_analysis/random.png').exists(),'A~F 및 무작위','tables/failure_case_categories.csv'),
('문헌 조사',(P/'references.bib').exists(),str(len(read('tables/related_work_comparison.csv')))+'편 원자료','tables/related_work_comparison.csv'),
('논문 작성',end,'국문·영문 초안 저장','reports/PAPER_DRAFT_KR.md')]
rows=[]
for i,(name,ok,progress,path) in enumerate(checks,1):
    status='COMPLETED' if ok else 'RUNNING'
    if end and not ok:status='SKIPPED_RESOURCE_LIMIT' if i in (4,5) and any(x.exists() and 'SKIPPED_RESOURCE_LIMIT' in x.read_text() for x in (F/'state').glob('stage_*.json')) else 'FAILED'
    if i==5 and end and n8<100:
        result=total['stages'].get(Q[2],{})
        status=result.get('status') if result.get('status') in ('SKIPPED_RESOURCE_LIMIT','FAILED','BLOCKED_NETWORK') else 'FAILED'
        progress+=f" / {result.get('reason','공통 표본 100장 미충족')}"
    rows.append([i,name,status,progress,path,'파일 존재' if (P/path).is_file() else '생성 대기','—' if ok else '상세 상태는 단계 로그','집계 완료' if ok else '다음 자동 집계'])
doc('reports/RESEARCH_CHECKLIST.md','# 연구 체크리스트\n\n'+now+'\n\n'+md(pd.DataFrame(rows,columns=['Task','작업','상태','진행','산출물','검증','제약','다음 단계']))+'\n\n연속 항법은 독립 출발점·이동량 부재로 UNSUPPORTED.')
