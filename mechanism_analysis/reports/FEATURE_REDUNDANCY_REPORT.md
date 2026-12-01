# FEATURE REDUNDANCY REPORT

UAV·지도 descriptor의 최근접 cosine 및 0.8 초과 이웃, 공간 반경 .05/.10/.20, k=3/5를 비교했다. 군집은 연결성분이다. 기하 제약 유사성은 정규화 설계 행의 내적에 기반한 대리지표다.

| condition   | feature               | method               | measure   |    mean |   median |    lo95 |   hi95 |    n |   missing |   scenes |
|:------------|:----------------------|:---------------------|:----------|--------:|---------:|--------:|-------:|-----:|----------:|---------:|
| A           | neighbors_005         | integrated_gradients | rho_abs   |  0.0011 |   0.0000 | -0.0206 | 0.0215 |  996 |        96 |       92 |
| A           | neighbors_010         | integrated_gradients | rho_abs   |  0.0006 |   0.0000 | -0.0198 | 0.0211 | 1070 |        22 |       92 |
| A           | neighbors_020         | integrated_gradients | rho_abs   | -0.0044 |   0.0000 | -0.0245 | 0.0139 | 1062 |        30 |       92 |
| A           | nearest_distance      | integrated_gradients | rho_abs   |  0.0033 |   0.0016 | -0.0176 | 0.0243 | 1089 |         3 |       92 |
| A           | knn3                  | integrated_gradients | rho_abs   | -0.0058 |   0.0051 | -0.0275 | 0.0158 | 1089 |         3 |       92 |
| A           | knn5                  | integrated_gradients | rho_abs   |  0.0001 |   0.0030 | -0.0216 | 0.0216 | 1089 |         3 |       92 |
| A           | spatial_component     | integrated_gradients | rho_abs   |  0.0042 |   0.0000 | -0.0169 | 0.0255 |  992 |       100 |       92 |
| A           | uav_nearest_cosine    | integrated_gradients | rho_abs   | -0.0013 |   0.0000 | -0.0222 | 0.0205 | 1089 |         3 |       92 |
| A           | uav_local_cosine      | integrated_gradients | rho_abs   |  0.0057 |   0.0051 | -0.0156 | 0.0276 | 1089 |         3 |       92 |
| A           | uav_n_cos08           | integrated_gradients | rho_abs   |  0.0191 |   0.0000 | -0.0132 | 0.0512 |  332 |       760 |       88 |
| A           | uav_component         | integrated_gradients | rho_abs   |  0.0208 |   0.0000 | -0.0110 | 0.0529 |  332 |       760 |       88 |
| A           | map_nearest_cosine    | integrated_gradients | rho_abs   | -0.0013 |   0.0000 | -0.0217 | 0.0187 | 1089 |         3 |       92 |
| A           | map_local_cosine      | integrated_gradients | rho_abs   |  0.0015 |  -0.0001 | -0.0199 | 0.0209 | 1089 |         3 |       92 |
| A           | map_n_cos08           | integrated_gradients | rho_abs   |  0.0076 |   0.0048 | -0.0265 | 0.0436 |  427 |       665 |       90 |
| A           | map_component         | integrated_gradients | rho_abs   |  0.0077 |   0.0039 | -0.0267 | 0.0439 |  427 |       665 |       90 |
| A           | constraint_similarity | integrated_gradients | rho_abs   | -0.0033 |  -0.0062 | -0.0250 | 0.0181 | 1089 |         3 |       92 |
