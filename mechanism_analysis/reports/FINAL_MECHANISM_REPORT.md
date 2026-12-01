# FINAL MECHANISM REPORT

IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 0.3736 [0.3446, 0.3999], n=1089였다. 매칭 효용 자체와 위치 효용의 상관은 -0.0029 [-0.0242, 0.0182], n=1089였다. 30% 제거에서 IG−무작위 오차 변화는 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182)였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.

| hypothesis   | description            | estimand                                                      | status              |   effect |    lo95 |    hi95 |    n |
|:-------------|:-----------------------|:--------------------------------------------------------------|:--------------------|---------:|--------:|--------:|-----:|
| H1           | Target mismatch        | Matching minus localization Spearman (IG)                     | PARTIALLY_SUPPORTED |   0.3736 |  0.3446 |  0.3999 | 1089 |
| H2           | Geometric verification | Association of inlier-set turnover with absolute error change | PARTIALLY_SUPPORTED |   0.3204 |  0.2912 |  0.3484 | 1076 |
| H3           | Spatial redundancy     | Density within 0.10 query widths vs absolute utility          | INCONCLUSIVE        |   0.0006 | -0.0198 |  0.0211 | 1070 |
| H4           | Non-additivity         | Mean absolute pair interaction (m)                            | SUPPORTED           |  25.7730 | 19.0559 | 33.2994 |  200 |
| H5           | Score resolution       | Five-bin minus continuous IG Spearman                         | PARTIALLY_SUPPORTED |  -0.0017 | -0.0055 |  0.0022 | 1089 |
| H6           | Metric sensitivity     | Displacement minus signed utility Spearman (IG)               | INCONCLUSIVE        |  -0.0228 | -0.0514 |  0.0048 | 1089 |

동일 프레임 내 상관을 구한 뒤 장면을 2,000회 복원 추출했다. 표의 n은 측정 가능한 프레임 수다. 기존 부호 있는 단일점 개입을 유지하고 절대 변화, 중심 변위, 다섯 공통점의 투영 변화를 보조 기준으로 추가했다. 미계산 위치는 블록 중심 대체 및 실패로 집계했다. 50m 추가 패널티 민감도도 비교했다. 자기 occlusion 비교는 정의상 일치한다.

고정된 데이터·매처·프롬프트의 탐색적 사후 분석이다. 장면 내 대응점을 독립 표본으로 세지 않았다. 부호 있는 오차 차이는 방향에 의존한다. 거리의 비선형성·재적합·중복 정보가 동시에 작용하므로 상호작용의 부호만으로 원인을 나눌 수 없다. Oracle 표본과 원자료 절대 위치 등록, 드문 큰 오차, 점수 상수로 인한 결측이 일반화를 제한한다.
