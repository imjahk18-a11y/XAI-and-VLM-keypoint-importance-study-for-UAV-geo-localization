# UAV 영상 위치 추정에서 설명 가능 인공지능과 비전 언어 모델의 특징점 중요도 비교 분석

최종 수집 결과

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

|   RQ | contrast                                        |   effect |   lo95 |   hi95 |    n | assessment   | interpretation                                                                     | scope                                           |
|-----:|:------------------------------------------------|---------:|-------:|-------:|-----:|:-------------|:-----------------------------------------------------------------------------------|:------------------------------------------------|
|    1 | integrated_gradients vs leave-one-out utility   |    0.008 | -0.008 |  0.028 | 1089 | INCONCLUSIVE | Positive association hypothesis. Frame means with scene-cluster interval.          | One matcher and dataset. Exploratory contrasts. |
|    2 | Qwen3-VL-4B-Instruct vs leave-one-out utility   |    0.013 | -0.013 |  0.040 | 1070 | INCONCLUSIVE | Positive association hypothesis. Frame means with scene-cluster interval.          | One matcher and dataset. Exploratory contrasts. |
|    3 | integrated_gradients minus Qwen3-VL-4B-Instruct |   -0.004 | -0.035 |  0.026 | 1063 | INCONCLUSIVE | Paired scene test, Holm p=1. All method contrasts in statistical_significance.csv. | One matcher and dataset. Exploratory contrasts. |
|    4 | Oracle minus original change in IG minus 2B     |   -0.022 | -0.099 |  0.047 |  193 | INCONCLUSIVE | Paired change in ranking gap conditional on selected control sample.               | One matcher and dataset. Exploratory contrasts. |
|    5 | Qwen3-VL-4B-Instruct minus Qwen3-VL-2B-Instruct |    0.018 | -0.015 |  0.054 | 1063 | INCONCLUSIVE | Paired scene test, Holm p=1. All method contrasts in statistical_significance.csv. | One matcher and dataset. Exploratory contrasts. |
|    6 | integrated_gradients minus confidence           |    0.004 | -0.019 |  0.028 | 1063 | INCONCLUSIVE | Paired scene test, Holm p=1. All method contrasts in statistical_significance.csv. | One matcher and dataset. Exploratory contrasts. |
