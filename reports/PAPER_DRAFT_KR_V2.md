# 특징점 중요도와 UAV 영상 위치 기여도의 불일치 분석

IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 0.3736 [0.3446, 0.3999], n=1089였다. 매칭 효용 자체와 위치 효용의 상관은 -0.0029 [-0.0242, 0.0182], n=1089였다. 30% 제거에서 IG−무작위 오차 변화는 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182)였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.

최종 집계 · 2026-12-01T15:20:15+09:00

**초록**  1112장의 UAV 영상에서 같은 LoMa 대응점에 대한 XAI·VLM·기하 점수를 비교했다. Qwen2B의 프레임 평균 위치 기여도 Spearman ρ는 -0.003 (95% CI -0.024~0.018, n=1080)였다. 정답 중심 포함 여부에 따라 원본 위치 RMSE가 36.3 m와 597.1 m로 달랐다.

## 1. 서론

GPS가 제한된 조건에서는 영상으로 위치를 추정할 수 있다. 대응점이 매칭 점수와 최종 위치 계산에서 수행하는 역할을 구분하기 위해 두 가지 반사실적 평가 기준을 적용했다.

## 2. 관련 연구

GLEAM과 SkyLink는 교차 시점 영상 관계를 설명하거나 검색 결과를 재정렬한다. Grad-ECLIP은 영상·텍스트 유사도를 설명한다. Max-logDet 특징 선택은 자세 최적화 조건을 고려한다. 본 실험에서는 개별 대응점의 중요도와 미터 오차 변화를 같은 영상에서 측정한다.

## 3. 방법

SIFT 후보 블록 최대 3개에서 고정 LoMa-B, 4방향 회전, MAGSAC++ 및 중심 투영을 수행했다. 매칭 효용은 descriptor 쌍을 영벡터로 교체한 점수 감소, 위치 효용은 원본 inlier 한 개를 제거하고 재추정한 부호 있는 오차 변화다. Occlusion의 자기비교는 정의상 일치한다. Grad-CAM은 후속 실험에서 복구한 매칭 점수 기울기를 사용했다. Oracle만 정답 위치로 블록을 선택했다.

## 4. 실험 조건

92개 구간, 고정 분할 1112장. 평가 기준 좌표는 미터당 4픽셀이다. RTX A6000 한 장에서 BF16 모델을 평가했다. IG 16단계, GradientSHAP 16회, 동일 패널의 정수 0~4 중요도, 30개 무작위 순위를 사용했다. 장면 bootstrap 1,000회, 장면별 짝검정과 Holm 보정을 사용했다. 전체 유효 표본과 방법 공통 표본을 별도 제공한다.

## 5. 결과

검증된 4B 출력 1112/1112, 8B 1112/1112, Oracle 제거 평가 200/200. 표에서 mean은 프레임 내 부호 있는 순위 상관의 평균이다.

### 절대 상관

| target       | method               |   mean |   lo95 |   hi95 |   n_valid |
|:-------------|:---------------------|-------:|-------:|-------:|----------:|
| localization | Qwen3-VL-2B-Instruct | -0.003 | -0.024 |  0.018 |      1080 |
| localization | Qwen3-VL-4B-Instruct |  0.013 | -0.013 |  0.040 |      1070 |
| localization | Qwen3-VL-8B-Instruct |  0.002 | -0.023 |  0.027 |       856 |
| localization | confidence           |  0.007 | -0.013 |  0.026 |      1089 |
| localization | grad_cam             |  0.030 |  0.007 |  0.052 |      1089 |
| localization | gradient_shap        |  0.011 | -0.011 |  0.033 |      1089 |
| localization | integrated_gradients |  0.008 | -0.008 |  0.028 |      1089 |
| localization | leverage             | -0.004 | -0.026 |  0.016 |      1089 |
| localization | occlusion            | -0.003 | -0.024 |  0.019 |      1089 |
| localization | random               |  0.001 | -0.002 |  0.005 |      1089 |
| localization | reprojection         | -0.017 | -0.039 |  0.005 |      1089 |
| localization | spatial_distribution |  0.004 | -0.022 |  0.027 |      1089 |
| matching     | Qwen3-VL-2B-Instruct | -0.008 | -0.027 |  0.010 |      1083 |
| matching     | Qwen3-VL-4B-Instruct | -0.013 | -0.032 |  0.005 |      1073 |
| matching     | Qwen3-VL-8B-Instruct | -0.007 | -0.031 |  0.018 |       857 |
| matching     | confidence           |  0.362 |  0.340 |  0.384 |      1092 |
| matching     | grad_cam             |  0.010 | -0.009 |  0.029 |      1092 |
| matching     | gradient_shap        |  0.363 |  0.339 |  0.387 |      1092 |
| matching     | integrated_gradients |  0.382 |  0.361 |  0.404 |      1092 |
| matching     | leverage             | -0.110 | -0.130 | -0.088 |      1092 |
| matching     | occlusion            |  1.000 |  1.000 |  1.000 |      1092 |
| matching     | random               | -0.002 | -0.005 |  0.002 |      1092 |
| matching     | reprojection         | -0.044 | -0.062 | -0.024 |      1092 |
| matching     | spatial_distribution | -0.087 | -0.110 | -0.064 |      1092 |

### 짝지은 방법 차이

| method1              | method2              |   mean_diff |   lo95 |   hi95 |    n |   p_holm |
|:---------------------|:---------------------|------------:|-------:|-------:|-----:|---------:|
| confidence           | Qwen3-VL-2B-Instruct |       0.010 | -0.021 |  0.037 | 1063 |    1.000 |
| confidence           | Qwen3-VL-4B-Instruct |      -0.008 | -0.042 |  0.025 | 1063 |    1.000 |
| grad_cam             | Qwen3-VL-2B-Instruct |       0.036 |  0.006 |  0.066 | 1063 |    0.856 |
| grad_cam             | Qwen3-VL-4B-Instruct |       0.017 | -0.017 |  0.051 | 1063 |    1.000 |
| integrated_gradients | Qwen3-VL-2B-Instruct |       0.014 | -0.013 |  0.041 | 1063 |    1.000 |
| integrated_gradients | Qwen3-VL-4B-Instruct |      -0.004 | -0.035 |  0.026 | 1063 |    1.000 |

### 블록 포함 조건

| inside   |   n |   rmse_m |   median_m |   failure_rate |
|:---------|----:|---------:|-----------:|---------------:|
| False    | 955 |  597.091 |    439.852 |          0.021 |
| True     | 157 |   36.300 |     20.896 |          0.000 |

### Oracle 상호작용

| xai                  | vlm                  |   delta_D |   lo95 |   hi95 |   n |
|:---------------------|:---------------------|----------:|-------:|-------:|----:|
| gradient_shap        | Qwen3-VL-2B-Instruct |    -0.013 | -0.087 |  0.057 | 193 |
| gradient_shap        | Qwen3-VL-4B-Instruct |     0.016 | -0.062 |  0.096 | 196 |
| integrated_gradients | Qwen3-VL-2B-Instruct |    -0.022 | -0.099 |  0.047 | 193 |
| integrated_gradients | Qwen3-VL-4B-Instruct |     0.008 | -0.065 |  0.091 | 196 |
| grad_cam             | Qwen3-VL-2B-Instruct |     0.008 | -0.074 |  0.085 | 193 |
| grad_cam             | Qwen3-VL-4B-Instruct |     0.057 | -0.022 |  0.140 | 196 |

### 모델 크기와 비용

| cohort        | method               |   common_frames |   mean |   lo95 |   hi95 |   top10 |   seconds |   gpu_gib |   attempted |   completed |   schema_success_rate |   frames_with_id_retry |   final_missing_ids |   marker_mention_rate |   rank_agreement_to_2B |   top30_delta_m |   top30_n |   repeat_frames |   repeat_rank_valid |   repeat_rho |   repeat_lo95 |   repeat_hi95 |   repeat_equal |
|:--------------|:---------------------|----------------:|-------:|-------:|-------:|--------:|----------:|----------:|------------:|------------:|----------------------:|-----------------------:|--------------------:|----------------------:|-----------------------:|----------------:|----------:|----------------:|--------------------:|-------------:|--------------:|--------------:|---------------:|
| 2B_4B         | Qwen3-VL-2B-Instruct |            1063 | -0.005 | -0.025 |  0.016 |   0.130 |    22.224 |     6.207 |        1112 |        1112 |                 1.000 |                      5 |                   0 |                 0.208 |                nan     |          64.829 |      1063 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-2B-Instruct |             841 | -0.007 | -0.029 |  0.016 |   0.121 |    25.589 |     6.207 |        1112 |        1112 |                 1.000 |                      5 |                   0 |                 0.201 |                nan     |          49.053 |       841 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| 2B_4B         | Qwen3-VL-4B-Instruct |            1063 |  0.014 | -0.012 |  0.040 |   0.138 |    25.249 |    11.241 |        1112 |        1112 |                 1.000 |                      1 |                   0 |                 0.120 |                 -0.086 |          27.763 |      1063 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-4B-Instruct |             841 |  0.024 | -0.003 |  0.052 |   0.141 |    29.005 |    11.241 |        1112 |        1112 |                 1.000 |                      1 |                   0 |                 0.105 |                 -0.086 |          45.432 |       841 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-8B-Instruct |             841 | -0.000 | -0.026 |  0.025 |   0.126 |    35.907 |    19.687 |        1112 |        1112 |                 1.000 |                      0 |                   0 |                 0.066 |                 -0.098 |          28.223 |       841 |         nan     |             nan     |      nan     |       nan     |       nan     |        nan     |

### 30% 제거

| method               | direction   |    n |   delta_m |    lo95 |    hi95 |   failure_rate |
|:---------------------|:------------|-----:|----------:|--------:|--------:|---------------:|
| Qwen3-VL-2B-Instruct | bottom      | 1112 |    14.917 | -15.752 |  50.767 |          0.024 |
| Qwen3-VL-2B-Instruct | top         | 1112 |    61.853 |  -1.026 | 156.363 |          0.024 |
| Qwen3-VL-4B-Instruct | bottom      | 1112 |     2.561 | -21.284 |  25.175 |          0.024 |
| Qwen3-VL-4B-Instruct | top         | 1112 |    26.688 | -10.832 |  73.813 |          0.024 |
| Qwen3-VL-8B-Instruct | bottom      | 1112 |     5.954 | -20.515 |  30.304 |          0.024 |
| Qwen3-VL-8B-Instruct | top         | 1112 |    12.671 | -15.246 |  39.134 |          0.024 |
| confidence           | bottom      | 1112 |    54.414 |  -7.401 | 138.605 |          0.024 |
| confidence           | top         | 1112 |     6.865 | -18.436 |  30.802 |          0.024 |
| grad_cam             | bottom      | 1112 |    27.589 |  -9.543 |  75.517 |          0.024 |
| grad_cam             | top         | 1112 |    29.722 |  -7.206 |  75.977 |          0.025 |
| gradient_shap        | bottom      | 1112 |     5.996 | -21.344 |  33.231 |          0.024 |
| gradient_shap        | top         | 1112 |    20.843 |  -9.097 |  50.717 |          0.024 |
| integrated_gradients | bottom      | 1112 |    17.295 | -22.234 |  72.045 |          0.025 |
| integrated_gradients | top         | 1112 |    85.192 |  -0.861 | 229.587 |          0.024 |
| leverage             | bottom      | 1112 |    89.524 |  -8.119 | 243.009 |          0.024 |
| leverage             | top         | 1112 |     2.809 | -21.661 |  20.898 |          0.024 |
| occlusion            | bottom      | 1095 |     3.216 | -23.597 |  32.548 |          0.009 |
| occlusion            | top         | 1095 |    41.618 |   0.826 |  86.689 |          0.009 |
| posthoc_utility      | bottom      | 1112 |     5.789 | -20.943 |  30.506 |          0.024 |
| posthoc_utility      | top         | 1112 |    22.056 |  -5.761 |  47.348 |          0.024 |
| random               | random      | 1112 |    51.643 |   3.369 | 112.499 |          0.024 |
| reprojection         | bottom      | 1112 |    12.940 | -13.589 |  38.448 |          0.025 |
| reprojection         | top         | 1112 |     8.642 | -16.010 |  33.350 |          0.024 |
| spatial_distribution | bottom      | 1112 |     1.335 | -22.933 |  25.124 |          0.024 |
| spatial_distribution | top         | 1112 |    14.577 | -11.992 |  36.201 |          0.024 |

### 실패 유형

| category   |   matches |   frames |   frame_share |   lo95 |   hi95 |
|:-----------|----------:|---------:|--------------:|-------:|-------:|
| A          |      9559 |      996 |         0.253 |  0.245 |  0.260 |
| B          |      8385 |      958 |         0.212 |  0.204 |  0.219 |
| C          |      8412 |      959 |         0.209 |  0.202 |  0.216 |
| D          |      9187 |      968 |         0.226 |  0.218 |  0.234 |
| E          |      2203 |      673 |         0.080 |  0.075 |  0.086 |
| F          |       445 |      281 |         0.020 |  0.018 |  0.024 |

## 6. Comparative evaluation

IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 0.3736 [0.3446, 0.3999], n=1089였다. 매칭 효용 자체와 위치 효용의 상관은 -0.0029 [-0.0242, 0.0182], n=1089였다. 30% 제거에서 IG−무작위 오차 변화는 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182)였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.

## 7. Mechanistic analysis

동일 영상에서 개별점 제거, 고정 inlier 재적합, 전체 후보·inlier 전용 robust 재추정을 비교했다. 쌍 개입은 원본과 Oracle의 같은 200장을 사용했다. 동일점 점수 동률과 5구간 양자화를 평가했다.

| hypothesis   | description            | estimand                                                      | status              |   effect |    lo95 |    hi95 |    n |
|:-------------|:-----------------------|:--------------------------------------------------------------|:--------------------|---------:|--------:|--------:|-----:|
| H1           | Target mismatch        | Matching minus localization Spearman (IG)                     | PARTIALLY_SUPPORTED |   0.3736 |  0.3446 |  0.3999 | 1089 |
| H2           | Geometric verification | Association of inlier-set turnover with absolute error change | PARTIALLY_SUPPORTED |   0.3204 |  0.2912 |  0.3484 | 1076 |
| H3           | Spatial redundancy     | Density within 0.10 query widths vs absolute utility          | INCONCLUSIVE        |   0.0006 | -0.0198 |  0.0211 | 1070 |
| H4           | Non-additivity         | Mean absolute pair interaction (m)                            | SUPPORTED           |  25.7730 | 19.0559 | 33.2994 |  200 |
| H5           | Score resolution       | Five-bin minus continuous IG Spearman                         | PARTIALLY_SUPPORTED |  -0.0017 | -0.0055 |  0.0022 | 1089 |
| H6           | Metric sensitivity     | Displacement minus signed utility Spearman (IG)               | INCONCLUSIVE        |  -0.0228 | -0.0514 |  0.0048 | 1089 |

## 8. Redundancy and interaction

IG 30% joint minus individual sum (m): -13.6691 [-37.4329, 4.4813], n=200. 오차 거리의 비선형성도 잔차에 기여할 수 있다.

같은 영상에서 Oracle 블록을 쓰면 IG의 위치 효용 상관은 원래 블록 대비 평균 -0.027 변했다(95% CI -0.075~0.020, n=198). 이 비교로 블록 선택이 중요도 순위를 일관되게 회복시킨다고 결론짓기 어렵다. 2B·4B·8B의 영상 내 동점률은 각각 38.8%, 45.9%, 67.6%였다. 동점은 순위의 구분 가능성을 제한했지만, IG를 5단계로 줄이는 통제에서는 평균 상관 저하를 확인하지 못했다. 기하 재추정과 위치 효용은 관련됐고, 공간 밀도만으로 단일점 기여도를 설명하기 어려웠다.

| target       |    mean |    lo95 |   hi95 |    n |
|:-------------|--------:|--------:|-------:|-----:|
| signed       |  0.0084 | -0.0089 | 0.0271 | 1089 |
| absolute     | -0.0059 | -0.0268 | 0.0147 | 1089 |
| displacement | -0.0143 | -0.0364 | 0.0071 | 1089 |
| matching     |  0.3825 |  0.3608 | 0.4023 | 1092 |
| projection   | -0.0165 | -0.0366 | 0.0026 | 1089 |
| penalty50    |  0.0089 | -0.0082 | 0.0273 | 1089 |

## 9. 논의

블록 선택 오류와 원래 위치 오차 사이의 연관이 크다. XAI와 VLM의 조건별 상대 차이는 같은 영상의 이중 차이와 신뢰구간으로 평가했다. 전체 영상에서 관찰된 작은 상관만으로 기하 기준을 대체하거나 VLM이 XAI를 보완한다고 보기 어렵다. 크기별 비교는 공통 프레임 표와 처리 비용을 함께 읽어야 한다.

## 10. 한계

단일 시스템, 지도 후보 검색 조건, 한 프롬프트와 지역 영상에 한정된다. 단일점 제거는 다중점 상호작용, 재추정의 불연속성, 실패 대체값에 민감하다. 위치 정답으로 고른 Oracle은 연구용이다. 연속 항법과 원지도 절대 좌표 교정은 평가할 수 없다.

## 11. 결론

매칭 점수 설명은 위치 기여도의 대리 지표로 별도 검증해야 한다. 정답 블록 포함률, 공통 표본, 측정 실패 및 짝지은 효과를 함께 보고해야 이 자료의 방법 비교를 해석할 수 있다.


## 12. References

- Xudong Lu and Zhi Zheng and Yi Wan and Yongxiang Yao and Annan Wang and Renrui Zhang and Panwang Xia and Qiong Wu and Qingyun Li and Weifeng Lin and Xiangyu Zhao and Peifeng Ma and Xue Yang and Hongsheng Li (2025). GLEAM: Learning to Match and Explain in Cross-View Geo-Localization. arXiv. [GLEAM: Learning to Match and Explain in Cross-View Geo-Localization](https://arxiv.org/abs/2509.07450)

- Bowen Liu and Pengyue Jia and Wanyu Wang and Derong Xu and Jiawei Cheng and Jiancheng Dong and Xiao Han and Zimo Zhao and Chao Zhang and Bowen Yu and Fangyu Hong and Xiangyu Zhao (2026). SkyLink: A Large Vision-Language Model Driven Re-ranking Framework for Cross-View UAV geolocalization. arXiv. [SkyLink: A Large Vision-Language Model Driven Re-ranking Framework for Cross-View UAV geolocalization](https://arxiv.org/abs/2603.08063)

- Chenyang Zhao and Kun Wang and Janet H. Hsiao and Antoni B. Chan (2025). Grad-ECLIP: Gradient-based Visual and Textual Explanations for CLIP. arXiv extended version. [Grad-ECLIP: Gradient-based Visual and Textual Explanations for CLIP](https://arxiv.org/abs/2502.18816)

- Ioannis E. Livieris and Emmanuel Pintelas and Niki Kiriakidou and Panagiotis Pintelas (2023). Explainable Image Similarity: Integrating Siamese Networks and Grad-CAM. Journal of Imaging. [Explainable Image Similarity: Integrating Siamese Networks and Grad-CAM](https://doi.org/10.3390/jimaging9100224)

- Yipu Zhao and Patricio A. Vela (2018). Good Feature Selection for Least Squares Pose Optimization in VO/VSLAM. IEEE/RSJ IROS. [Good Feature Selection for Least Squares Pose Optimization in VO/VSLAM](https://arxiv.org/abs/1905.07807)

- Vitali Petsiuk and Abir Das and Kate Saenko (2018). RISE: Randomized Input Sampling for Explanation of Black-box Models. BMVC. [RISE: Randomized Input Sampling for Explanation of Black-box Models](https://arxiv.org/abs/1806.07421)

- David Nordström and Johan Edstedt and Georg Bökman and Jonathan Astermark and Anders Heyden and Viktor Larsson and Mårten Wadenbäck and Michael Felsberg and Fredrik Kahl (2026). LoMa: Local Feature Matching Revisited. arXiv version. [LoMa: Local Feature Matching Revisited](https://arxiv.org/abs/2604.04931)

- Mukund Sundararajan and Ankur Taly and Qiqi Yan (2017). Axiomatic Attribution for Deep Networks. ICML. [Axiomatic Attribution for Deep Networks](https://proceedings.mlr.press/v70/sundararajan17a.html)

- Yifan Li and Yifan Du and Kun Zhou and Jinpeng Wang and Wayne Xin Zhao and Ji-Rong Wen (2023). Evaluating Object Hallucination in Large Vision-Language Models. EMNLP. [Evaluating Object Hallucination in Large Vision-Language Models](https://aclanthology.org/2023.emnlp-main.20/)

- Mark Cummins and Paul Newman (2008). FAB-MAP: Probabilistic Localization and Mapping in the Space of Appearance. International Journal of Robotics Research. [FAB-MAP: Probabilistic Localization and Mapping in the Space of Appearance](https://www.robots.ox.ac.uk/~mobile/Papers/IJRR_2008_FabMap.pdf)


- Daniel Barath and Jana Noskova and Maksym Ivashechkin and Jiri Matas (2020). [MAGSAC++, a Fast, Reliable and Accurate Robust Estimator](https://openaccess.thecvf.com/content_CVPR_2020/html/Barath_MAGSAC_a_Fast_Reliable_and_Accurate_Robust_Estimator_CVPR_2020_paper.html)

- Ian Covert and Scott Lundberg and Su-In Lee (2021). [Explaining by Removing: A Unified Framework for Model Explanation](https://jmlr.org/papers/v22/20-1316.html)

- Mukund Sundararajan and Kedar Dhamdhere and Ashish Agarwal (2020). [The Shapley Taylor Interaction Index](https://proceedings.mlr.press/v119/sundararajan20a.html)
