# RESEARCH FINDINGS

IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 0.3736 [0.3446, 0.3999], n=1089였다. 매칭 효용 자체와 위치 효용의 상관은 -0.0029 [-0.0242, 0.0182], n=1089였다. 30% 제거에서 IG−무작위 오차 변화는 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182)였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.

| hypothesis   | description            | estimand                                                      | status              |   effect |    lo95 |    hi95 |    n |
|:-------------|:-----------------------|:--------------------------------------------------------------|:--------------------|---------:|--------:|--------:|-----:|
| H1           | Target mismatch        | Matching minus localization Spearman (IG)                     | PARTIALLY_SUPPORTED |   0.3736 |  0.3446 |  0.3999 | 1089 |
| H2           | Geometric verification | Association of inlier-set turnover with absolute error change | PARTIALLY_SUPPORTED |   0.3204 |  0.2912 |  0.3484 | 1076 |
| H3           | Spatial redundancy     | Density within 0.10 query widths vs absolute utility          | INCONCLUSIVE        |   0.0006 | -0.0198 |  0.0211 | 1070 |
| H4           | Non-additivity         | Mean absolute pair interaction (m)                            | SUPPORTED           |  25.7730 | 19.0559 | 33.2994 |  200 |
| H5           | Score resolution       | Five-bin minus continuous IG Spearman                         | PARTIALLY_SUPPORTED |  -0.0017 | -0.0055 |  0.0022 | 1089 |
| H6           | Metric sensitivity     | Displacement minus signed utility Spearman (IG)               | INCONCLUSIVE        |  -0.0228 | -0.0514 |  0.0048 | 1089 |
