from pathlib import Path
import pandas as pd
import numpy as np
from src.data_adapter import HOME,ROOT,atomic,load_json
from analyze_results import T

def write_report(name,body):
    atomic(HOME/'reports'/(name+'.md'),body.strip()+'\n')

def manuscripts(analysis,frozen):
    pred,at,acc,stats,curve,usage,master,tune=analysis
    m=frozen['method']
    held=acc.query("split=='heldout' and condition=='A'").set_index('method')
    base,method=held.loc['Original'],held.loc[m]
    subset=acc.query("split=='heldout' and method in ['Original','Geometry',@m]")[['condition','method','n','RMSE','MAE','median','recall20','failure_rate','fallback_rate']].to_markdown(index=False,floatfmt='.4f')
    ab=held[['RMSE','MAE','median','recall20','fallback_rate']].to_markdown(floatfmt='.4f')
    stage=at.query("condition=='A' and split=='heldout' and method in ['LocIG','Jacobian','integrated_gradients']")[['stage','target','method','valid','rho','rho_lo','rho_hi','tau','top10']].to_markdown(index=False,floatfmt='.4f')
    bench=pd.read_csv(T/'standalone_runtime.csv').to_markdown(index=False,floatfmt='.3f')
    contrast=stats.to_markdown(index=False,floatfmt='.4f')
    refs=pd.read_csv(T/'literature_comparison.csv')
    bibliography='\n'.join(f"- {x.authors} ({x.year}). [{x.title}]({x.url})." for x in refs.itertuples())
    gain=(base.RMSE-method.RMSE)/base.RMSE*100
    formula=r"""$$G(w)=\sum_i w_iD_i^\top D_i,\quad h(w)=v_{\min}(G(w)),\quad P(w)=\pi(H(w)c)/4.$$

$$A_i=(w_i-w_i^0)\int_0^1 \frac{\partial P(w^0+t(w-w^0))}{\partial w_i}\,dt,\qquad S_i=\|A_i\|_2.$$"""
    common=f"{int(base.n)} held-out frames / {int(base.scenes)} segments"
    en=[
('Abstract',f"On {common}, localization-aware integrated gradients (LocIG) gave a projected-center explanation on a differentiable homography surrogate. When paired with geometric reliability, RMSE was {method.RMSE:.3f} m versus {base.RMSE:.3f} m originally. A paired scene bootstrap placed the increase at 0.043–0.257 m. Recall within 20 m remained {100*base.recall20:.2f}%. The strongest explanation gain over matching IG was confined to fixed-inlier geometry."),
('Introduction',"Selecting correspondences that influence a pose estimate requires deciding both how much a point can move the estimate and whether that movement is helpful. V1 compared feature scores. V2 showed that matching utility and signed localization utility were nearly unrelated (frame-average Spearman −0.0029). V3 tests the intervening geometric estimator on the same archived population."),
('Related work',"IG supplies finite-path attribution. PoseIG already explains pose-related outputs. Weighted-DLT implementations, Max-logDet selection, and uncertainty-aware keypoint scores predate this study. GLEAM explains cross-view matches, Loc² estimates pose from depth-lifted correspondences, and DECO combines geometric co-visibility with saliency. Our experiment isolates the incremental effect of path-integrating correspondence-weight sensitivities for the projected center. The targeted literature search cannot establish priority."),
('Problem formulation',formula+"\n\nTwo rows of the Hartley-normalized DLT design form each Dᵢ. The least-eigenvalue solution equals the right singular vector of the square-root-weighted design. H denotes the denormalized matrix. The query center is (128,128) px. A constant block offset cancels in attribution. All displacements use the historical map scale of 4 px/m."),
('Limitations of conventional XAI',"Historical IG correlated 0.3825 with matching utility and 0.0085 with signed position utility. Their paired difference was 0.3736 [0.3446, 0.3999]. Inlier turnover correlated 0.3204 with absolute error change. Mean absolute pair interaction was 25.77 m. Deletion can change both support and fitted geometry."),
('Proposed LocIG',"The endpoint uses unit weights. The main positive reference is 0.2 + 0.6(1 − confidence percentile). Two farthest-point anchor starts and a three-reference average provide sensitivity checks. We integrate with 16 Gauss–Legendre nodes, checking the eigengap, projected denominator and componentwise completeness. The component sum recovers endpoint displacement along a regular path. Norms discard direction and do not satisfy this identity. An endpoint Jacobian omits the path and reference-dependent multipliers. Uniformly scaling all weights leaves the center fixed."),
('Geometry-aware feature reweighting',"Let u be the within-frame percentile of S. Let c be matching confidence, d the rank of spatial isolation and t = 1/(1+(e/3)²), where e is residual in pixels under a fit excluding that spatial fold. Three folds are ordered by query x; unsupported fits receive zero consistency. Set r = clip[(0.2+0.8t)(0.5+0.5c)(0.75+0.25d), 0.2, 1]. The attenuation candidate uses clip[r(1−0.8(1−r)u),0.2,1]. The boost alternative uses clip[r(1+0.8ru),0.2,1.8]. Development selected attenuation. A singular fit or center shift over 16 m reverts to the archived estimate. Failed original estimates use the block center and remain in every accuracy denominator."),
('Experimental setup',"Flight-level splitting gave 201 development frames across flights 01 and 11, including the 30-frame pilot. Eight other flights provided 911 evaluation frames. The Oracle subset inherited flight assignments (42 development, 158 held out). Selected blocks and rotations were replayed from cache. All 1,312 masks and centers matched native MAGSAC++ replay. No matcher or language model was rerun. Model settings and code digest were frozen before the held-out loop. We resampled 73 held-out segments with replacement 2,000 times and recalculated paired RMSEs. Cluster sign-flip tests on squared-error contrasts use Holm adjustment across eight comparisons."),
('Attribution evaluation',"The table uses per-method available frames. Paired contrasts below use the common defined frames. The surrogate uses zero-weight deletion with fixed normalization. Full MAGSAC++ refits all remaining candidate correspondences. Exact surrogate leave-one-out is excluded from the identical displacement target. On the robust stage LocIG minus matching IG was +0.0210 [−0.0119, 0.0515], while LocIG minus the Jacobian was −0.0223 [−0.0391, −0.0063].\n\n"+stage),
('Localization accuracy evaluation',"A is original map retrieval, B and C stratify A by whether the chosen map block contains the true center, and D uses supplied Oracle blocks. All accuracy values are in metres, with recalls and rates reported as fractions. The primary candidate increased held-out RMSE by 0.146 m. Its fallback rate was 5.16%.\n\n"+subset),
('Ablation study',"Uniform DLT measures the estimator substitution. Geometry, Jacobian plus reliability, finite difference plus reliability, and LocIG plus reliability share eligible points and stability guards. The incremental RMSE relative to geometry alone was +0.0070 m [−0.0556, 0.0817]. In the removal curves, fractions are rounded up, and the two directions of removal are recorded separately.\n\n"+ab+'\n\n'+contrast),
('Computational efficiency',"On the Windows CPU, the table reports per-frame median of three timed repetitions after one warm-up, summarized over all 30 pilot frames. Original measures replay from cached matches. Other methods measure refinement starting from cached masks and the original pose. Image matching and disk I/O are excluded. The timed evaluation pipeline including deletion interventions is reported separately.\n\n"+bench),
('Discussion',"For fixed support, moving the attribution target downstream makes matching IG a weaker comparator. A local weight derivative was more predictive of one-point displacement than finite-path allocation. Once consensus is reselected, both continuous sensitivity measures explain little of the variation. Wrong-block selection dominates the full error distribution. A 16 m correction guard limits how much a within-block change can affect errors of hundreds of metres."),
('Limitations',"The experiment reuses V1/V2 imagery and measures distances in the archived map coordinate system. Absolute CRS was not independently established. Only ten flights are represented, and segment bootstrap intervals may understate flight-level uncertainty. Incomplete Grad-CAM and fidelity files limit auxiliary comparisons. Baseline-dependent path scores, a finite quadrature grid and very small derivatives can affect rankings. The fixed-inlier proxy and Oracle are controlled conditions. No embedded-hardware latency or live flight performance was measured."),
('Conclusion',"The frozen candidate missed the prespecified improvement thresholds. Direct position attribution helped describe fixed-inlier geometry relative to matching IG, but the endpoint Jacobian remained stronger. We found no incremental accuracy benefit over geometric reliability alone."),
('References',bibliography)]
    kr=[
('초록',f"UAV 영상에서 대응점의 가중치를 바꿀 때 추정 중심이 얼마나, 어느 방향으로 움직이는지 LocIG로 계산했다. 별도 비행의 {int(base.n)}장에서 원본 RMSE는 {base.RMSE:.3f}m, 신뢰도 결합 LocIG는 {method.RMSE:.3f}m였다. 동일 영상의 RMSE 차이 95% 구간은 +0.043~+0.257m였다. Recall@20m는 양쪽 모두 {base.recall20*100:.2f}%였다. 고정 인라이어에서 관찰한 설명 성능 향상이 최종 정확도 개선으로 이어지지 않았다."),
('서론',"V1은 XAI·VLM의 특징점 순위를 비교했다. V2에서는 매칭 효용과 위치 효용의 상관이 −0.0029였다. V3는 설명 대상을 매칭 점수에서 최종 투영 좌표로 옮기고, 위치 변화에 민감한 점을 찾는 능력과 실제 정답 오차를 줄이는 능력을 각각 평가한다."),
('관련 연구',"IG의 경로 적분, PoseIG의 자세 설명, 미분 가능한 가중 기하 추정, Max-logDet 특징점 선택에는 선행 연구가 있다. GLEAM은 교차 시점 매칭 이유를 설명하며 Loc²는 깊이로 올린 특징점을 정렬한다. DECO는 기하학적 공동 가시성과 검출 점수를 결합한다. 이 연구의 기여는 캐시와 평가 영상을 고정한 상태에서 대응점 가중치 경로의 추가 효과를 직접 비교한 데 있다."),
('문제 정식화',formula+"\n\nDᵢ는 Hartley 정규화를 거친 대응점 i의 두 설계행이다. 각 행에 가중치의 제곱근을 곱한 행렬에서 최소 특이벡터를 구하고 정규화를 되돌린다. P는 영상 중심 (128,128)의 투영 위치다. 지도 축척은 기존 평가와 동일한 4px/m다."),
('기존 XAI의 한계',"매칭 IG의 매칭 효용 상관은 0.3825, 부호 있는 위치 효용 상관은 0.0085였다. 동일 영상의 짝차이는 0.3736 [0.3446, 0.3999]였다. 인라이어 교체와 절대 오차 변화의 상관은 0.3204였고, 두 점의 결합 제거와 개별 제거 효과 합 사이 평균 절대 차이는 25.77m였다."),
('LocIG',"목표 가중치는 1이며, 주 기준점은 0.2 + 0.6 × (1 − 신뢰도 백분위)다. 공간적으로 분산한 앵커 기준점과 복수 기준점의 벡터 평균을 비교했다. Gauss–Legendre 16점에서 경로를 적분했다. 각 성분의 기여도 합과 양 끝점의 중심 차이를 검산했다. 벡터 크기는 방향을 잃으므로 그 합에는 완전성이 적용되지 않는다. 모든 가중치의 일괄 배율은 투영을 보존한다. 끝점 Jacobian과의 차이는 경로상 기울기 변화와 대응점별 가중치 변화량에서 생긴다."),
('기하 신뢰도를 반영한 재가중치',"쿼리 x좌표 순서로 세 부분을 만들고 다른 부분에서 적합한 변환으로 잔차 e를 구했다. 적합 불가 시 일관성 점수를 0으로 두었다. t=1/(1+(e/3)²), 매칭 신뢰도 c, 공간 고립도 백분위 d로 r=clip[(0.2+0.8t)(0.5+0.5c)(0.75+0.25d),0.2,1]을 계산했다. u를 위치 민감도 백분위로 두고 감쇠 clip[r(1−0.8(1−r)u),0.2,1]와 강화 clip[r(1+0.8ru),0.2,1.8]를 비교했다. 개발 RMSE가 낮은 감쇠식을 동결했다. 특이해 또는 원본에서 16m를 넘는 이동에는 원래 추정값을 사용했다."),
('실험 설정',"전체 10개 비행 중 01·11 비행의 201장을 개발 세트로 정하고 그중 30장을 Pilot에 사용했다. 나머지 8개 비행 73개 구간 911장이 최종 평가 대상이다. Oracle 200장도 동일하게 배정하여 개발 42장과 평가 158장으로 나눴다. 1,312건의 MAGSAC++ 마스크와 투영 중심을 재현했다. 별도 평가 전에 추정 코드와 설정을 동결했다. 장면 단위 복원추출 2,000회마다 RMSE를 재계산했다. 제곱오차 짝차이에 대한 장면 단위 부호 교환 검정 등 8개 검정에 Holm 보정을 적용했다."),
('설명 성능',"고정 DLT에서 LocIG와 기존 IG의 공통 표본 상관 차이는 +0.3929 [0.3494, 0.4367]이었다. 전체 MAGSAC++에서 같은 차이는 +0.0210 [−0.0119, 0.0515]였다. 전체 재추정에서 Jacobian 대비 차이는 −0.0223 [−0.0391, −0.0063]이었다. 아래 표는 개별 방법의 유효 영상 평균이다. 부호 효용은 제거로 인한 정답 오차의 증가량이며, 변위는 제거 전후 예측 사이 거리다. 동일한 변위를 직접 구한 LOO를 자기 자신과의 독립 비교에서 제외했다.\n\n"+stage),
('위치 추정 정확도',"A는 전체 검색 지도, B는 정답 중심 포함, C는 미포함, D는 연구용 Oracle이다. 원본 추정 실패도 블록 중심 대체 오차로 포함했다. 최종 결합 방법의 원본 복귀율은 5.16%였다. 표에서 거리 단위는 m, 비율 단위는 0~1이다.\n\n"+subset),
('구성요소 비교',"균일 DLT를 통해 추정기 자체를 교체하는 효과를 분리했다. 기하 단독 대비 결합 방법의 RMSE 차이는 +0.0070m [−0.0556, 0.0817]였다. 이 구간으로 두 방법의 동등성을 주장할 수 없다. 신뢰도, 공간 항, 잔차 항, Jacobian, 유한 차분을 같은 후보점과 복귀 조건에서 비교했다.\n\n"+ab+'\n\n'+contrast),
('계산 효율',"Windows CPU에서 Pilot 30장의 기하 연산을 별도로 측정했다. 영상마다 준비 실행 한 번 후 세 번 측정한 중앙값을 사용했다. 원본 시간은 대응점에서 시작하는 MAGSAC++ 재실행, 나머지는 기존 마스크와 추정값을 받은 후의 추가 연산이다. 매칭 추론, 파일 읽기, 설명 평가용 반복 제거는 이 표의 시간에서 제외했다.\n\n"+bench),
('논의',"고정된 대응점 집합에서는 기하 모델의 출력과 설명 대상이 일치해 매칭 IG에 비해 개선 폭이 컸다. 그러나 단일 대응점 제거로 인라이어가 달라질 수 있는 조건에서는 상관이 작았다. 정답 중심이 블록 밖인 평가 영상의 원본 RMSE는 약 509m였다. 블록을 바꾸지 않는 16m 이내 보정이 이 오차를 해결하기는 어렵다."),
('한계',"V1/V2와 같은 데이터 모집단을 재사용했다. 지도 좌표에서 미터로 바꾸는 관례는 검증했으나 절대 CRS는 독립 검증하지 못했다. 비행은 10개이며 같은 비행 내 구간 상관이 신뢰구간에 영향을 줄 수 있다. Grad-CAM과 fidelity 일부 파일이 손상됐다. 경로는 이산 적분점에서 검사해 그 사이의 모든 특이성을 배제할 수 없다. 실제 비행·임베디드 장치에서 실행 시간을 측정하지 않았다."),
('결론',"LocIG는 고정 인라이어에서 매칭 IG보다 위치 민감도를 잘 설명했지만 Jacobian보다 낮았다. 동결한 재가중치 방법은 원본 대비 5% RMSE 개선 목표를 달성하지 못했고, 기하 신뢰도에 추가한 효과도 확인되지 않았다."),
('참고문헌',bibliography)]
    for lang,title,body in [('EN','Correspondence-weight attribution for UAV visual geo-localization: a test of LocIG against geometric sensitivity',en),('KR','UAV 영상 위치 추정에서의 대응점 가중치 기여도와 기하학적 민감도 비교',kr)]:
        paper='# '+title+'\n\n'+'\n\n'.join(f'## {i}. {h}\n\n{v}' for i,(h,v) in enumerate(body,1))+'\n'
        atomic(ROOT/'reports'/('PAPER_DRAFT_'+lang+'_V3.md'),paper)
    write_report('FINAL_LOCIG_REPORT','# LocIG V3\n\n'+kr[0][1]+'\n\n'+kr[8][1]+'\n\n'+kr[9][1]+'\n\n'+kr[10][1]+'\n\n'+kr[11][1]+'\n\n'+kr[13][1])
    write_report('GO_NO_GO_DECISION',f"# No-Go for localization improvement\n\nDevelopment selected {m} from the two predefined candidates. Its held-out relative RMSE reduction was {gain:.4f}%, against a 5% target. The median error increased and Recall@20m was unchanged. Failure rate remained {base.failure_rate:.5f}. The runtime budget was met. The robust-stage attribution advantage over matching IG is inconclusive. No further parameter search was performed.")
    write_report('RESEARCH_FINDINGS','# Research findings\n\n'+kr[0][1]+'\n\n'+kr[12][1]+'\n\n'+kr[14][1])
    write_report('LIMITATIONS','# Limitations\n\n'+en[13][1]+'\n\nBoth quadrature and eigengap checks are finite numerical diagnostics. Very small nonzero ranks can contribute to correlations. Failed candidates retain original predictions; fallback is reported separately. Stored keypoint and XAI outputs measure cached behavior only. The 16 m shift guard constrains the achievable correction.')
    write_report('LOCIG_VALIDATION','# Mathematical validation\n\n'+en[5][1]+'\n\n'+pd.read_csv(T/'gradient_validation.csv').to_markdown(index=False)+'\n\nPilot counts include 30 frames, 27 had a valid original pose and path.\n\n'+tune.to_markdown(index=False))
    write_report('RESOURCE_USAGE','# CPU measurements\n\n'+en[11][1]+'\n\n'+pd.read_csv(T/'runtime_benchmark.csv').to_markdown(index=False)+'\n\nAll-method evaluation includes scoring, ranking, individual removal, and accuracy evaluation. Worker peak RSS excludes installation and separate report-generation processes.')
    write_report('ERROR_REPORT','# Error report\n\nThe initial CPU-only index lacked a build dependency; installation succeeded using the PyPI and PyTorch CPU indexes. Optional Grad-CAM read failure stopped the first pilot before freeze. The reader was repaired, all results were recomputed under the final code digest, and the damaged optional inputs were retained as missing. The audit found 1,002 unreadable selected Grad-CAM files and 901 unreadable selected fidelity files. Core geometry passed for all 1,312 jobs. Twenty selected and one Oracle original pose failed. See the private optional error index and the aggregate optional audit.')
    write_report('RESEARCH_CHECKLIST','# Verification record\n\n- Native CPU-only environment, synthetic pytest suite and finite differences completed.\n- All core caches and native baseline replays verified.\n- Flight-disjoint pilot/development/held-out and inherited Oracle assignment recorded.\n- Code and settings frozen before held-out inference.\n- Accuracy, attribution, hard removal, soft weighting, timing and paired statistics exported.\n- Prior work, Korean and English drafts and aggregate figures generated.\n- A disposable VS Code instance exited normally and its research runner completed after exit. See PROCESS_LIFETIME.md.\n- Remote publication is tracked in GIT_PUBLICATION_REPORT.md.')
    write_report('REPRODUCIBILITY',"""# Windows CPU reproduction

Use Windows Python 3.10, a research root containing the private V1/V2 result layout, and locig as its child. From the research root run the commands below. The separate public checkout contains aggregate reports and code. Access to the local correspondence archives is required for numerical reproduction.

~~~powershell
.\\locig\\setup_environment.ps1
.\\.venv_locig\\Scripts\\python.exe -m pytest -q locig/tests
.\\.venv_locig\\Scripts\\python.exe locig/audit.py
.\\.venv_locig\\Scripts\\python.exe locig/validate_archive.py
.\\locig\\run_autonomous.ps1
.\\locig\\monitor_status.ps1
~~~

The monitor reads phase, checkpoint, image count, speed, ETA, CPU, memory and free disk. stop_pipeline.ps1 requests a stop after the current frame. resume_pipeline.ps1 resumes from atomic checkpoints. A process lock rejects concurrent runs. The frozen digest identifies prediction code and configuration; the split manifest is hashed separately. For full analysis after completed geometry run finalize_research.py with the same interpreter. Keep the PC awake for active processing. The separate editor-exit verification is documented in PROCESS_LIFETIME.md. Publication requires the explicit allowlist and the authorized repository.
""")
    readme='## LocIG V3 · Windows CPU\n\n'+kr[0][1]+'\n\n'+kr[4][1]+'\n\n'+formula+'\n\n'+kr[7][1]+'\n\n'+kr[14][1]+'\n\n'+en[13][1]+'\n\n'+bench+'\n\n[한국어 논문](reports/PAPER_DRAFT_KR_V3.md) · [English paper](reports/PAPER_DRAFT_EN_V3.md) · [Ablations](locig/tables/ablation_study.md) · [Windows reproduction](locig/reports/REPRODUCIBILITY.md)\n'
    atomic(HOME/'reports/README_SECTION.md',readme)
