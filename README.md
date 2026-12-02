# Comparative Analysis of XAI and Vision-Language Models for Keypoint Importance in UAV Visual Geo-Localization

UAV 영상 위치 추정에서 설명 가능 인공지능과 비전 언어 모델의 특징점 중요도 비교 분석

최종 수집 결과. UAV 영상과 위성 지도에서 같은 대응점에 부여한 XAI·VLM·기하 점수가 특징점 제거 후 위치 오차 변화를 얼마나 예측하는지 측정했다.

## 결과

| method               |   A_spearman_mean |   A_spearman_lo95 |   A_spearman_hi95 |   A_spearman_n_valid |   D_spearman_mean |
|:---------------------|------------------:|------------------:|------------------:|---------------------:|------------------:|
| Qwen3-VL-2B-Instruct |            -0.003 |            -0.024 |             0.018 |                 1080 |             0.033 |
| Qwen3-VL-4B-Instruct |             0.013 |            -0.013 |             0.040 |                 1070 |            -0.038 |
| Qwen3-VL-8B-Instruct |             0.002 |            -0.023 |             0.027 |                  856 |           nan     |
| confidence           |             0.007 |            -0.013 |             0.026 |                 1089 |             0.011 |
| grad_cam             |             0.030 |             0.007 |             0.052 |                 1089 |             0.025 |
| gradient_shap        |             0.011 |            -0.011 |             0.033 |                 1089 |            -0.007 |
| integrated_gradients |             0.008 |            -0.008 |             0.028 |                 1089 |            -0.010 |
| leverage             |            -0.004 |            -0.026 |             0.016 |                 1089 |             0.000 |
| occlusion            |            -0.003 |            -0.024 |             0.019 |                 1089 |             0.005 |
| random               |             0.001 |            -0.002 |             0.005 |                 1089 |             0.000 |
| reprojection         |            -0.017 |            -0.039 |             0.005 |                 1089 |             0.008 |
| spatial_distribution |             0.004 |            -0.022 |             0.027 |                 1089 |             0.031 |
    
A는 이미지 검색으로 선택한 지도, D는 정답 중심을 포함하는 연구용 Oracle 지도다. rho는 이미지별 Spearman 계수의 평균이고 CI는 장면 단위 95% 구간이다. 미측정 항목은 빈 값이다. 전체 결과와 검정은 [통합 표](tables/FINAL_MASTER_RESULTS.csv), [연구 질문](tables/research_question_summary.csv), [짝비교](tables/statistical_significance.csv)에 있다.

![공통 프레임의 위치 효용 상관](figures/xai_vlm_scatter.png)

## 실험과 평가

UAV-VisLoc에서 구성한 1,112장, 92개 구간을 평가했다. 지역 지도에서 SIFT로 최대 세 블록을 제안한 뒤 고정한 iMatch/LoMa-B와 네 방향 회전, MAGSAC++로 중심 위치를 구한다. 각 inlier의 고정 ID를 따라 IG, GradientSHAP, Grad-CAM, descriptor occlusion, Qwen과 confidence·재투영 오차·leverage·공간 분포·무작위 기준선을 비교한다. GT는 평가와 Oracle 블록 선택에만 사용한다.

각 inlier 제거 후 고정 inlier 재적합과 전체 대응점 재적합을 따로 수행한다. 상위·하위·무작위·사후 효용 순위에서 5–50%를 제거한다. 매칭 충실도 기준은 descriptor를 가렸을 때의 매칭 점수 변화다. 원본·정답 포함·미포함·Oracle 조건과 공통 프레임 결과를 비교한다. 장면 단위 1,000회 bootstrap과 Holm 보정 짝검정을 사용한다.

## 재현

실험 환경은 Linux, Python 3.11, RTX A6000 한 장이다. 실제 설치 버전은 requirements.txt, 모델 리비전과 해시는 tables/model_identity.csv에 있다. 공개된 수치에서 통합 표와 산점도를 재생성하는 CPU 명령은 프로젝트 루트에서 실행한다.

```bash
python -m pip install numpy pandas matplotlib tabulate
python followup/paper_summary.py
```

전체 추론에는 허가받은 archive.zip, 기존 iMatch 저장소의 커밋 55f57f9691ae0b672f06b9d751cc16f274e088ed, LoMa 가중치 및 Qwen 공식 리비전이 필요하다. iMatch는 vendor/trone-imatch에 별도 준비하고 configs/autonomous.yaml의 archive 경로를 로컬 파일로 설정한다. 서버에서 검증한 기존 연구 재개 진입점은 `bash resume_pipeline.sh`이다. GPU와 quota 도구, tmux 및 기존 체크포인트가 필요하다. 신규 장비에서 환경을 처음부터 재구성하는 검증은 수행하지 않았다. [iMatch](https://github.com/yijuuuun/trone-imatch) · [모델 식별표](tables/model_identity.csv)

## 해석 및 자료

동일 특징점의 매칭 점수와 실제 미터 오차를 나란히 평가하고, 잘못 선택된 블록에 의한 영향을 paired Oracle 실험으로 분리했다. 단일 매처와 자료, 프롬프트, 상호작용에 의존하는 제거 효용이 일반화를 제한한다. 연속 항법은 독립 출발점과 이동량 부재로 평가할 수 없다. 사례의 표식 언급은 의미 설명의 한계를 보여 주며, 전체 환각률은 별도 검증이 필요하다.

- 통계와 모델 비용은 tables/, figures/에 있다. Qwen 크기별 시간과 GPU 메모리는 tables/vlm_scaling_comparison.csv를 참고한다.
- 국·영문 초안, 실패 사례 해석, 재현 절차와 선행 연구 비교는 reports/에 있다.
- scripts/는 원래 실험 코드, block_control/은 블록 통제, followup/은 확장 분석을 담는다.
- 공개 묶음은 연구자 작성 코드와 공유가 허용된 집계 결과를 담는다. 데이터와 가중치, 제3자 소스의 이용과 재배포에는 각 원 제공처의 조건이 적용된다. 원본 영상이 포함된 사례 그림은 로컬 연구 자료로 보관한다.


## Mechanism Analysis

The paired excess of IG correlation with matching over signed localization utility was 0.3736 [0.3446, 0.3999], n=1089. Matching utility correlated with localization utility at -0.0029 [-0.0242, 0.0182], n=1089. The paired IG-minus-random difference for 30% deletion was 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182).

Within frames we compared fixed-inlier refits with robust fits on all candidates and on the original inliers. Pair and group interventions used the same 200 original and Oracle images. Quantization controls pooled midranks into equal-width percentile bins. Intervals resample scenes 2,000 times. The hypotheses are exploratory.

[Mechanistic analysis and limitations](mechanism_analysis/reports/FINAL_MECHANISM_REPORT.md)

## Research motivation and reproduction

In paired images, replacing the selected block with an oracle changed IG correlation by -0.027 (95% CI -0.075 to 0.020, n=198). Across the original blocks, 2B, 4B and 8B had within-image tie rates of 38.8%, 45.9% and 67.6%. Ties limited score resolution, but five-bin IG quantization did not establish a reduction in mean correlation. Inlier turnover was associated with absolute error change. Spatial density gave little evidence of explaining single-point utility.

The study tests six hypotheses covering target choice, geometric refitting, redundancy, interaction, score ties and alternative localization metrics. The pair/group controls reuse the same 200 frames in each tile condition. Distance nonlinearity and refitting both contribute to the measured departures from additivity. The analysis does not separate their causal shares.

With the original private caches, iMatch environment and data layout restored, run `bash mechanism_analysis/run_autonomous.sh` from the study root. Inspect `mechanism_analysis/state/progress.json`. On the analysis server, `.venv/bin/python mechanism_analysis/tests/check_outputs.py` validates the generated outputs. The public repository includes aggregate CSVs, plots and methods. Replaying interventions requires the private caches.

## LocIG V3 · Windows CPU

UAV 영상에서 대응점의 가중치를 바꿀 때 추정 중심이 얼마나, 어느 방향으로 움직이는지 LocIG로 계산했다. 별도 비행의 911장에서 원본 RMSE는 475.278m, 신뢰도 결합 LocIG는 475.424m였다. 동일 영상의 RMSE 차이 95% 구간은 +0.043~+0.257m였다. Recall@20m는 양쪽 모두 8.01%였다. 고정 인라이어에서 관찰한 설명 성능 향상이 최종 정확도 개선으로 이어지지 않았다.

매칭 IG의 매칭 효용 상관은 0.3825, 부호 있는 위치 효용 상관은 0.0085였다. 동일 영상의 짝차이는 0.3736 [0.3446, 0.3999]였다. 인라이어 교체와 절대 오차 변화의 상관은 0.3204였고, 두 점의 결합 제거와 개별 제거 효과 합 사이 평균 절대 차이는 25.77m였다.

$$G(w)=\sum_i w_iD_i^\top D_i,\quad h(w)=v_{\min}(G(w)),\quad P(w)=\pi(H(w)c)/4.$$

$$A_i=(w_i-w_i^0)\int_0^1 \frac{\partial P(w^0+t(w-w^0))}{\partial w_i}\,dt,\qquad S_i=\|A_i\|_2.$$

전체 10개 비행 중 01·11 비행의 201장을 개발 세트로 정하고 그중 30장을 Pilot에 사용했다. 나머지 8개 비행 73개 구간 911장이 최종 평가 대상이다. Oracle 200장도 동일하게 배정하여 개발 42장과 평가 158장으로 나눴다. 1,312건의 MAGSAC++ 마스크와 투영 중심을 재현했다. 별도 평가 전에 추정 코드와 설정을 동결했다. 장면 단위 복원추출 2,000회마다 RMSE를 재계산했다. 제곱오차 짝차이에 대한 장면 단위 부호 교환 검정 등 8개 검정에 Holm 보정을 적용했다.

LocIG는 고정 인라이어에서 매칭 IG보다 위치 민감도를 잘 설명했지만 Jacobian보다 낮았다. 동결한 재가중치 방법은 원본 대비 5% RMSE 개선 목표를 달성하지 못했고, 기하 신뢰도에 추가한 효과도 확인되지 않았다.

The experiment reuses V1/V2 imagery and measures distances in the archived map coordinate system. Absolute CRS was not independently established. Only ten flights are represented, and segment bootstrap intervals may understate flight-level uncertainty. Incomplete Grad-CAM and fidelity files limit auxiliary comparisons. Baseline-dependent path scores, a finite quadrature grid and very small derivatives can affect rankings. The fixed-inlier proxy and Oracle are controlled conditions. No embedded-hardware latency or live flight performance was measured.

| method            |   n |   mean_ms |   median_ms |   p95_ms |
|:------------------|----:|----------:|------------:|---------:|
| Confidence        |  30 |     0.356 |       0.287 |    0.811 |
| Geometry          |  30 |     1.126 |       0.906 |    2.572 |
| Jacobian          |  30 |     0.576 |       0.510 |    1.185 |
| LocIG             |  30 |     2.986 |       2.991 |    5.665 |
| LocIG+Reliability |  30 |     3.825 |       3.392 |    7.492 |
| Max-logDet        |  30 |     4.654 |       0.596 |   33.328 |
| Original          |  30 |     1.030 |       0.662 |    2.639 |

[한국어 논문](reports/PAPER_DRAFT_KR_V3.md) · [English paper](reports/PAPER_DRAFT_EN_V3.md) · [Ablations](locig/tables/ablation_study.md) · [Windows reproduction](locig/reports/REPRODUCIBILITY.md)
