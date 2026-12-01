# Analyzing the Discrepancy Between Keypoint Importance and Localization Utility in UAV Visual Geo-Localization

The paired excess of IG correlation with matching over signed localization utility was 0.3736 [0.3446, 0.3999], n=1089. Matching utility correlated with localization utility at -0.0029 [-0.0242, 0.0182], n=1089. The paired IG-minus-random difference for 30% deletion was 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182).

Final aggregation · 2026-12-01T15:20:15+09:00

**Abstract**  We evaluated explanation and geometric rankings on the same LoMa correspondences in 1112 UAV frames. Qwen2B achieved mean within-frame Spearman correlation -0.003 (95% CI -0.024 to 0.018, n=1080) with the error change after point deletion. Localization RMSE was 36.3 m for frames with the annotated center inside the selected tile and 597.1 m otherwise.

## 1. Introduction

Visual localization can supply position evidence when GPS is unavailable. A descriptor that strongly influences matching may have little influence on the projected query center. We examine these quantities separately.

## 2. Related work

GLEAM explains cross-view matches, SkyLink reranks retrieved candidates, and Grad-ECLIP attributes image–text similarity. Geometric feature selection studies the conditioning of pose optimization. We test scores assigned to individual matched points against physical error. Bibliographic records and scope are in references.bib and tables/related_work_comparison.csv.

## 3. Methods

We used up to three SIFT-proposed tiles, frozen LoMa-B, four rotations, MAGSAC++ and homography center projection. Descriptor-pair zeroing measures matching score change. Deleting a baseline inlier and refitting estimates signed change in position error. Occlusion evaluated against its own perturbation is a positive control. Grad-CAM uses the restored matching-score gradient. Only the Oracle selector reads ground truth.

## 4. Experimental setup

The evaluation covers 1112 frames in 92 segments at four map pixels per meter. We used a single RTX A6000, 16 IG integration steps, 16 GradientSHAP samples, 0–4 VLM ratings, 30 random rankings and 1,000 segment bootstrap replicates. Paired scene signed-rank tests use Holm adjustment. Undefined correlations and unequal method coverage are retained in the CSV.

## 5. Results

Validated outputs include 1112/1112 for 4B, 1112/1112 for 8B and 200/200 Oracle frames with ablation. Means summarize signed within-frame rank correlations.

### Absolute correlations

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

### Paired differences

| method1              | method2              |   mean_diff |   lo95 |   hi95 |    n |   p_holm |
|:---------------------|:---------------------|------------:|-------:|-------:|-----:|---------:|
| confidence           | Qwen3-VL-2B-Instruct |       0.010 | -0.021 |  0.037 | 1063 |    1.000 |
| confidence           | Qwen3-VL-4B-Instruct |      -0.008 | -0.042 |  0.025 | 1063 |    1.000 |
| grad_cam             | Qwen3-VL-2B-Instruct |       0.036 |  0.006 |  0.066 | 1063 |    0.856 |
| grad_cam             | Qwen3-VL-4B-Instruct |       0.017 | -0.017 |  0.051 | 1063 |    1.000 |
| integrated_gradients | Qwen3-VL-2B-Instruct |       0.014 | -0.013 |  0.041 | 1063 |    1.000 |
| integrated_gradients | Qwen3-VL-4B-Instruct |      -0.004 | -0.035 |  0.026 | 1063 |    1.000 |

### Tile containment

| inside   |   n |   rmse_m |   median_m |   failure_rate |
|:---------|----:|---------:|-----------:|---------------:|
| False    | 955 |  597.091 |    439.852 |          0.021 |
| True     | 157 |   36.300 |     20.896 |          0.000 |

### Paired tile interactions

| xai                  | vlm                  |   delta_D |   lo95 |   hi95 |   n |
|:---------------------|:---------------------|----------:|-------:|-------:|----:|
| gradient_shap        | Qwen3-VL-2B-Instruct |    -0.013 | -0.087 |  0.057 | 193 |
| gradient_shap        | Qwen3-VL-4B-Instruct |     0.016 | -0.062 |  0.096 | 196 |
| integrated_gradients | Qwen3-VL-2B-Instruct |    -0.022 | -0.099 |  0.047 | 193 |
| integrated_gradients | Qwen3-VL-4B-Instruct |     0.008 | -0.065 |  0.091 | 196 |
| grad_cam             | Qwen3-VL-2B-Instruct |     0.008 | -0.074 |  0.085 | 193 |
| grad_cam             | Qwen3-VL-4B-Instruct |     0.057 | -0.022 |  0.140 | 196 |

### Model size and cost

| cohort        | method               |   common_frames |   mean |   lo95 |   hi95 |   top10 |   seconds |   gpu_gib |   attempted |   completed |   schema_success_rate |   frames_with_id_retry |   final_missing_ids |   marker_mention_rate |   rank_agreement_to_2B |   top30_delta_m |   top30_n |   repeat_frames |   repeat_rank_valid |   repeat_rho |   repeat_lo95 |   repeat_hi95 |   repeat_equal |
|:--------------|:---------------------|----------------:|-------:|-------:|-------:|--------:|----------:|----------:|------------:|------------:|----------------------:|-----------------------:|--------------------:|----------------------:|-----------------------:|----------------:|----------:|----------------:|--------------------:|-------------:|--------------:|--------------:|---------------:|
| 2B_4B         | Qwen3-VL-2B-Instruct |            1063 | -0.005 | -0.025 |  0.016 |   0.130 |    22.224 |     6.207 |        1112 |        1112 |                 1.000 |                      5 |                   0 |                 0.208 |                nan     |          64.829 |      1063 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-2B-Instruct |             841 | -0.007 | -0.029 |  0.016 |   0.121 |    25.589 |     6.207 |        1112 |        1112 |                 1.000 |                      5 |                   0 |                 0.201 |                nan     |          49.053 |       841 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| 2B_4B         | Qwen3-VL-4B-Instruct |            1063 |  0.014 | -0.012 |  0.040 |   0.138 |    25.249 |    11.241 |        1112 |        1112 |                 1.000 |                      1 |                   0 |                 0.120 |                 -0.086 |          27.763 |      1063 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-4B-Instruct |             841 |  0.024 | -0.003 |  0.052 |   0.141 |    29.005 |    11.241 |        1112 |        1112 |                 1.000 |                      1 |                   0 |                 0.105 |                 -0.086 |          45.432 |       841 |          35.000 |              35.000 |        1.000 |         1.000 |         1.000 |          1.000 |
| all_available | Qwen3-VL-8B-Instruct |             841 | -0.000 | -0.026 |  0.025 |   0.126 |    35.907 |    19.687 |        1112 |        1112 |                 1.000 |                      0 |                   0 |                 0.066 |                 -0.098 |          28.223 |       841 |         nan     |             nan     |      nan     |       nan     |       nan     |        nan     |

### 30% deletion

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

### Failure categories

| category   |   matches |   frames |   frame_share |   lo95 |   hi95 |
|:-----------|----------:|---------:|--------------:|-------:|-------:|
| A          |      9559 |      996 |         0.253 |  0.245 |  0.260 |
| B          |      8385 |      958 |         0.212 |  0.204 |  0.219 |
| C          |      8412 |      959 |         0.209 |  0.202 |  0.216 |
| D          |      9187 |      968 |         0.226 |  0.218 |  0.234 |
| E          |      2203 |      673 |         0.080 |  0.075 |  0.086 |
| F          |       445 |      281 |         0.020 |  0.018 |  0.024 |

## 6. Comparative evaluation

The paired excess of IG correlation with matching over signed localization utility was 0.3736 [0.3446, 0.3999], n=1089. Matching utility correlated with localization utility at -0.0029 [-0.0242, 0.0182], n=1089. The paired IG-minus-random difference for 30% deletion was 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182).

## 7. Mechanistic analysis

Within frames we compared fixed-inlier refits with robust fits on all candidates and on the original inliers. Pair and group interventions used the same 200 original and Oracle images. Quantization controls pooled midranks into equal-width percentile bins. Intervals resample scenes 2,000 times. The hypotheses are exploratory.

| hypothesis   | description            | estimand                                                      | status              |   effect |    lo95 |    hi95 |    n |
|:-------------|:-----------------------|:--------------------------------------------------------------|:--------------------|---------:|--------:|--------:|-----:|
| H1           | Target mismatch        | Matching minus localization Spearman (IG)                     | PARTIALLY_SUPPORTED |   0.3736 |  0.3446 |  0.3999 | 1089 |
| H2           | Geometric verification | Association of inlier-set turnover with absolute error change | PARTIALLY_SUPPORTED |   0.3204 |  0.2912 |  0.3484 | 1076 |
| H3           | Spatial redundancy     | Density within 0.10 query widths vs absolute utility          | INCONCLUSIVE        |   0.0006 | -0.0198 |  0.0211 | 1070 |
| H4           | Non-additivity         | Mean absolute pair interaction (m)                            | SUPPORTED           |  25.7730 | 19.0559 | 33.2994 |  200 |
| H5           | Score resolution       | Five-bin minus continuous IG Spearman                         | PARTIALLY_SUPPORTED |  -0.0017 | -0.0055 |  0.0022 | 1089 |
| H6           | Metric sensitivity     | Displacement minus signed utility Spearman (IG)               | INCONCLUSIVE        |  -0.0228 | -0.0514 |  0.0048 | 1089 |

## 8. Redundancy and interaction

IG 30% joint minus individual sum (m): -13.6691 [-37.4329, 4.4813], n=200. Distance nonlinearity also contributes to non-additivity. These interventions do not establish a unique underlying cause.

In paired images, replacing the selected block with an oracle changed IG correlation by -0.027 (95% CI -0.075 to 0.020, n=198). Across the original blocks, 2B, 4B and 8B had within-image tie rates of 38.8%, 45.9% and 67.6%. Ties limited score resolution, but five-bin IG quantization did not establish a reduction in mean correlation. Inlier turnover was associated with absolute error change. Spatial density gave little evidence of explaining single-point utility.

| target       |    mean |    lo95 |   hi95 |    n |
|:-------------|--------:|--------:|-------:|-----:|
| signed       |  0.0084 | -0.0089 | 0.0271 | 1089 |
| absolute     | -0.0059 | -0.0268 | 0.0147 | 1089 |
| displacement | -0.0143 | -0.0364 | 0.0071 | 1089 |
| matching     |  0.3825 |  0.3608 | 0.4023 | 1092 |
| projection   | -0.0165 | -0.0366 | 0.0026 | 1089 |
| penalty50    |  0.0089 | -0.0082 | 0.0273 | 1089 |

## 9. Discussion

Tile selection is strongly associated with absolute localization error. The paired interaction estimates how rankings change with the tile on the same frame. Small associations alone do not establish improvements over geometric controls, complementarity or equivalence. Scaling comparisons require common-frame estimates and costs.

## 10. Limitations

Inference is conditional on one matcher, retrieval rule, prompt and dataset. Deletion interacts with other points and robust refitting. Tile-center fallback affects failed estimates. The Oracle is an experimental control. Temporal navigation and independent absolute map registration cannot be evaluated.

## 11. Conclusion

Matching-score explanations require independent validation as localization-utility estimates. Reporting tile coverage, common samples, failures and paired effects makes the interpretation conditional on the actual retrieval setting.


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
