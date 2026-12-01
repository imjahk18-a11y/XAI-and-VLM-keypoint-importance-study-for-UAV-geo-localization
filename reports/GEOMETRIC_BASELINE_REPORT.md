# 기하 기준선

| method               |   mean |   lo95 |   hi95 |   n_valid |
|:---------------------|-------:|-------:|-------:|----------:|
| Qwen3-VL-2B-Instruct | -0.003 | -0.024 |  0.018 |      1080 |
| Qwen3-VL-4B-Instruct |  0.013 | -0.013 |  0.040 |      1070 |
| Qwen3-VL-8B-Instruct |  0.002 | -0.023 |  0.027 |       856 |
| confidence           |  0.007 | -0.013 |  0.026 |      1089 |
| grad_cam             |  0.030 |  0.007 |  0.052 |      1089 |
| gradient_shap        |  0.011 | -0.011 |  0.033 |      1089 |
| integrated_gradients |  0.008 | -0.008 |  0.028 |      1089 |
| leverage             | -0.004 | -0.026 |  0.016 |      1089 |
| occlusion            | -0.003 | -0.024 |  0.019 |      1089 |
| random               |  0.001 | -0.002 |  0.005 |      1089 |
| reprojection         | -0.017 | -0.039 |  0.005 |      1089 |
| spatial_distribution |  0.004 | -0.022 |  0.027 |      1089 |

leverage는 정규화한 호모그래피 설계행렬 투영행렬의 대응쌍 두 대각원소 합이다. 추가한 spatial_distribution은 양 영상에서 크기 정규화 후 최근접 다른 inlier 최대 3개까지의 평균 거리를 양쪽에서 평균했다. 거리·영향력은 서로 다른 속성이다. Random은 프레임 ID와 20261130으로 결정한 30개 순위로 평가했다. 방법 간 효과·Holm 보정은 paired_method_comparison.csv에 기록했다.


## 공통 영상의 효과

| method1    | method2              |   mean_diff |   lo95 |   hi95 |    n |   p_holm |
|:-----------|:---------------------|------------:|-------:|-------:|-----:|---------:|
| confidence | grad_cam             |      -0.026 | -0.055 |  0.002 | 1063 |    1.000 |
| confidence | gradient_shap        |      -0.002 | -0.030 |  0.022 | 1063 |    1.000 |
| confidence | integrated_gradients |      -0.004 | -0.028 |  0.019 | 1063 |    1.000 |
| confidence | Qwen3-VL-2B-Instruct |       0.010 | -0.021 |  0.037 | 1063 |    1.000 |
| confidence | Qwen3-VL-4B-Instruct |      -0.008 | -0.042 |  0.025 | 1063 |    1.000 |
| leverage   | grad_cam             |      -0.036 | -0.068 | -0.007 | 1063 |    1.000 |
| leverage   | gradient_shap        |      -0.013 | -0.048 |  0.018 | 1063 |    1.000 |
| leverage   | integrated_gradients |      -0.014 | -0.046 |  0.014 | 1063 |    1.000 |
| leverage   | Qwen3-VL-2B-Instruct |      -0.000 | -0.029 |  0.030 | 1063 |    1.000 |
| leverage   | Qwen3-VL-4B-Instruct |      -0.019 | -0.057 |  0.015 | 1063 |    1.000 |

표에서 차이의 부호는 기준선에서 해당 방법을 뺀 값이다. 이 대비 중 장면별 검정의 Holm 보정 p<0.05를 만족한 비교는 0개였다. 비유의 결과만으로 동등성을 주장할 수 없다.
