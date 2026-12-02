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
