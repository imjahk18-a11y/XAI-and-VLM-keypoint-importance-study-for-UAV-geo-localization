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

## 평가 기준과 지도 블록

| target       |    mean |    lo95 |   hi95 |    n |
|:-------------|--------:|--------:|-------:|-----:|
| signed       |  0.0084 | -0.0089 | 0.0271 | 1089 |
| absolute     | -0.0059 | -0.0268 | 0.0147 | 1089 |
| displacement | -0.0143 | -0.0364 | 0.0071 | 1089 |
| matching     |  0.3825 |  0.3608 | 0.4023 | 1092 |
| projection   | -0.0165 | -0.0366 | 0.0026 | 1089 |
| penalty50    |  0.0089 | -0.0082 | 0.0273 | 1089 |

같은 영상에서 Oracle 블록을 쓰면 IG의 위치 효용 상관은 원래 블록 대비 평균 -0.027 변했다(95% CI -0.075~0.020, n=198). 이 비교로 블록 선택이 중요도 순위를 일관되게 회복시킨다고 결론짓기 어렵다. 2B·4B·8B의 영상 내 동점률은 각각 38.8%, 45.9%, 67.6%였다. 동점은 순위의 구분 가능성을 제한했지만, IG를 5단계로 줄이는 통제에서는 평균 상관 저하를 확인하지 못했다. 기하 재추정과 위치 효용은 관련됐고, 공간 밀도만으로 단일점 기여도를 설명하기 어려웠다.

30% 제거의 평균 짝차이 신뢰구간은 장면 bootstrap으로 구했다. Holm 보정 p값은 장면별 차이의 부호순위 검정으로, 평균의 검정과 추정 대상이 다르다. 선택 사항인 새 그룹 귀속 순위 학습은 수행하지 않았다.
