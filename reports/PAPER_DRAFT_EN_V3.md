# Correspondence-weight attribution for UAV visual geo-localization: a test of LocIG against geometric sensitivity

## 1. Abstract

On 911 held-out frames / 73 segments, localization-aware integrated gradients (LocIG) gave a projected-center explanation on a differentiable homography surrogate. When paired with geometric reliability, RMSE was 475.424 m versus 475.278 m originally. A paired scene bootstrap placed the increase at 0.043–0.257 m. Recall within 20 m remained 8.01%. The strongest explanation gain over matching IG was confined to fixed-inlier geometry.

## 2. Introduction

Selecting correspondences that influence a pose estimate requires deciding both how much a point can move the estimate and whether that movement is helpful. V1 compared feature scores. V2 showed that matching utility and signed localization utility were nearly unrelated (frame-average Spearman −0.0029). V3 tests the intervening geometric estimator on the same archived population.

## 3. Related work

IG supplies finite-path attribution. PoseIG already explains pose-related outputs. Weighted-DLT implementations, Max-logDet selection, and uncertainty-aware keypoint scores predate this study. GLEAM explains cross-view matches, Loc² estimates pose from depth-lifted correspondences, and DECO combines geometric co-visibility with saliency. Our experiment isolates the incremental effect of path-integrating correspondence-weight sensitivities for the projected center. The targeted literature search cannot establish priority.

## 4. Problem formulation

$$G(w)=\sum_i w_iD_i^\top D_i,\quad h(w)=v_{\min}(G(w)),\quad P(w)=\pi(H(w)c)/4.$$

$$A_i=(w_i-w_i^0)\int_0^1 \frac{\partial P(w^0+t(w-w^0))}{\partial w_i}\,dt,\qquad S_i=\|A_i\|_2.$$

Two rows of the Hartley-normalized DLT design form each Dᵢ. The least-eigenvalue solution equals the right singular vector of the square-root-weighted design. H denotes the denormalized matrix. The query center is (128,128) px. A constant block offset cancels in attribution. All displacements use the historical map scale of 4 px/m.

## 5. Limitations of conventional XAI

Historical IG correlated 0.3825 with matching utility and 0.0085 with signed position utility. Their paired difference was 0.3736 [0.3446, 0.3999]. Inlier turnover correlated 0.3204 with absolute error change. Mean absolute pair interaction was 25.77 m. Deletion can change both support and fitted geometry.

## 6. Proposed LocIG

The endpoint uses unit weights. The main positive reference is 0.2 + 0.6(1 − confidence percentile). Two farthest-point anchor starts and a three-reference average provide sensitivity checks. We integrate with 16 Gauss–Legendre nodes, checking the eigengap, projected denominator and componentwise completeness. The component sum recovers endpoint displacement along a regular path. Norms discard direction and do not satisfy this identity. An endpoint Jacobian omits the path and reference-dependent multipliers. Uniformly scaling all weights leaves the center fixed.

## 7. Geometry-aware feature reweighting

Let u be the within-frame percentile of S. Let c be matching confidence, d the rank of spatial isolation and t = 1/(1+(e/3)²), where e is residual in pixels under a fit excluding that spatial fold. Three folds are ordered by query x; unsupported fits receive zero consistency. Set r = clip[(0.2+0.8t)(0.5+0.5c)(0.75+0.25d), 0.2, 1]. The attenuation candidate uses clip[r(1−0.8(1−r)u),0.2,1]. The boost alternative uses clip[r(1+0.8ru),0.2,1.8]. Development selected attenuation. A singular fit or center shift over 16 m reverts to the archived estimate. Failed original estimates use the block center and remain in every accuracy denominator.

## 8. Experimental setup

Flight-level splitting gave 201 development frames across flights 01 and 11, including the 30-frame pilot. Eight other flights provided 911 evaluation frames. The Oracle subset inherited flight assignments (42 development, 158 held out). Selected blocks and rotations were replayed from cache. All 1,312 masks and centers matched native MAGSAC++ replay. No matcher or language model was rerun. Model settings and code digest were frozen before the held-out loop. We resampled 73 held-out segments with replacement 2,000 times and recalculated paired RMSEs. Cluster sign-flip tests on squared-error contrasts use Holm adjustment across eight comparisons.

## 9. Attribution evaluation

The table uses per-method available frames. Paired contrasts below use the common defined frames. The surrogate uses zero-weight deletion with fixed normalization. Full MAGSAC++ refits all remaining candidate correspondences. Exact surrogate leave-one-out is excluded from the identical displacement target. On the robust stage LocIG minus matching IG was +0.0210 [−0.0119, 0.0515], while LocIG minus the Jacobian was −0.0223 [−0.0391, −0.0063].

| stage   | target       | method               |   valid |     rho |   rho_lo |   rho_hi |     tau |   top10 |
|:--------|:-------------|:---------------------|--------:|--------:|---------:|---------:|--------:|--------:|
| fixed   | absolute     | Jacobian             |     896 |  0.4039 |   0.3735 |   0.4337 |  0.3396 |  0.3067 |
| fixed   | absolute     | LocIG                |     891 |  0.2963 |   0.2634 |   0.3296 |  0.2332 |  0.2293 |
| fixed   | absolute     | integrated_gradients |     896 | -0.0230 |  -0.0478 |   0.0006 | -0.0157 |  0.1072 |
| fixed   | displacement | Jacobian             |     896 |  0.5053 |   0.4680 |   0.5429 |  0.4743 |  0.3819 |
| fixed   | displacement | LocIG                |     891 |  0.3669 |   0.3304 |   0.4047 |  0.2987 |  0.2439 |
| fixed   | displacement | integrated_gradients |     896 | -0.0278 |  -0.0528 |  -0.0040 | -0.0152 |  0.1101 |
| fixed   | signed       | Jacobian             |     896 | -0.0151 |  -0.0300 |  -0.0002 | -0.0132 |  0.2876 |
| fixed   | signed       | LocIG                |     891 | -0.0171 |  -0.0368 |   0.0015 | -0.0151 |  0.2388 |
| fixed   | signed       | integrated_gradients |     896 |  0.0145 |  -0.0063 |   0.0361 |  0.0098 |  0.1233 |
| magsac  | absolute     | Jacobian             |     901 |  0.0329 |   0.0090 |   0.0556 |  0.0241 |  0.1524 |
| magsac  | absolute     | LocIG                |     896 |  0.0124 |  -0.0107 |   0.0343 |  0.0061 |  0.1428 |
| magsac  | absolute     | integrated_gradients |     901 |  0.0007 |  -0.0231 |   0.0239 |  0.0010 |  0.1313 |
| magsac  | displacement | Jacobian             |     901 |  0.0342 |   0.0071 |   0.0605 |  0.0270 |  0.1514 |
| magsac  | displacement | LocIG                |     896 |  0.0101 |  -0.0148 |   0.0345 |  0.0081 |  0.1338 |
| magsac  | displacement | integrated_gradients |     901 | -0.0102 |  -0.0344 |   0.0157 | -0.0061 |  0.1329 |
| magsac  | signed       | Jacobian             |     901 | -0.0063 |  -0.0288 |   0.0165 | -0.0042 |  0.1444 |
| magsac  | signed       | LocIG                |     896 |  0.0001 |  -0.0230 |   0.0229 |  0.0018 |  0.1550 |
| magsac  | signed       | integrated_gradients |     901 |  0.0054 |  -0.0133 |   0.0251 |  0.0043 |  0.1411 |

## 10. Localization accuracy evaluation

A is original map retrieval, B and C stratify A by whether the chosen map block contains the true center, and D uses supplied Oracle blocks. All accuracy values are in metres, with recalls and rates reported as fractions. The primary candidate increased held-out RMSE by 0.146 m. Its fallback rate was 5.16%.

| condition   | method            |   n |     RMSE |      MAE |   median |   recall20 |   failure_rate |   fallback_rate |
|:------------|:------------------|----:|---------:|---------:|---------:|-----------:|---------------:|----------------:|
| A           | Geometry          | 911 | 475.4171 | 396.1468 | 395.0797 |     0.0801 |         0.0088 |          0.0538 |
| A           | LocIG+Reliability | 911 | 475.4241 | 396.1560 | 395.2509 |     0.0801 |         0.0088 |          0.0516 |
| A           | Original          | 911 | 475.2781 | 396.0330 | 394.6797 |     0.0801 |         0.0088 |          0.0000 |
| B           | Geometry          | 117 |  35.5060 |  24.3732 |  18.8059 |     0.5299 |         0.0000 |          0.0085 |
| B           | LocIG+Reliability | 117 |  35.4969 |  24.3646 |  18.8113 |     0.5299 |         0.0000 |          0.0085 |
| B           | Original          | 117 |  35.4795 |  24.3516 |  18.8065 |     0.5299 |         0.0000 |          0.0000 |
| C           | Geometry          | 794 | 509.0590 | 450.9295 | 440.9377 |     0.0139 |         0.0101 |          0.0605 |
| C           | LocIG+Reliability | 794 | 509.0666 | 450.9414 | 440.9344 |     0.0139 |         0.0101 |          0.0579 |
| C           | Original          | 794 | 508.9104 | 450.8022 | 440.4136 |     0.0139 |         0.0101 |          0.0000 |
| D           | Geometry          | 158 |  53.3956 |  34.4976 |  25.2735 |     0.3861 |         0.0000 |          0.0127 |
| D           | LocIG+Reliability | 158 |  53.3398 |  34.4669 |  25.2888 |     0.3861 |         0.0000 |          0.0127 |
| D           | Original          | 158 |  53.2596 |  34.4007 |  25.1572 |     0.3861 |         0.0000 |          0.0000 |

## 11. Ablation study

Uniform DLT measures the estimator substitution. Geometry, Jacobian plus reliability, finite difference plus reliability, and LocIG plus reliability share eligible points and stability guards. The incremental RMSE relative to geometry alone was +0.0070 m [−0.0556, 0.0817]. In the removal curves, fractions are rounded up, and the two directions of removal are recorded separately.

| method               |     RMSE |      MAE |   median |   recall20 |   fallback_rate |
|:---------------------|---------:|---------:|---------:|-----------:|----------------:|
| Confidence           | 475.4398 | 396.1630 | 394.6011 |     0.0801 |          0.0494 |
| FD+Reliability       | 475.3952 | 396.1270 | 395.2824 |     0.0801 |          0.0538 |
| Geometry             | 475.4171 | 396.1468 | 395.0797 |     0.0801 |          0.0538 |
| Jacobian             | 475.3847 | 396.1262 | 395.2993 |     0.0801 |          0.0538 |
| Jacobian+Reliability | 475.3952 | 396.1270 | 395.2824 |     0.0801 |          0.0538 |
| LocIG                | 475.3848 | 396.1263 | 394.9388 |     0.0801 |          0.0516 |
| LocIG+Boost          | 475.4024 | 396.1386 | 394.9851 |     0.0801 |          0.0538 |
| LocIG+Reliability    | 475.4241 | 396.1560 | 395.2509 |     0.0801 |          0.0516 |
| Max-logDet           | 475.3255 | 396.0755 | 395.5984 |     0.0801 |          0.0538 |
| NoRobust             | 475.4141 | 396.1468 | 395.0200 |     0.0801 |          0.0516 |
| NoSpatial            | 475.4277 | 396.1578 | 395.2314 |     0.0801 |          0.0538 |
| Original             | 475.2781 | 396.0330 | 394.6797 |     0.0801 |          0.0000 |
| Robust               | 475.4311 | 396.1685 | 394.9900 |     0.0801 |          0.0527 |
| Uniform              | 475.4171 | 396.1504 | 395.3804 |     0.0801 |          0.0527 |

| metric          | A                 | B                    |   n |   scenes |   delta |    lo95 |    hi95 |   p_cluster_signflip |   p_holm |
|:----------------|:------------------|:---------------------|----:|---------:|--------:|--------:|--------:|---------------------:|---------:|
| RMSE            | LocIG+Reliability | Original             | 911 |       73 |  0.1460 |  0.0435 |  0.2566 |               0.0065 |   0.0390 |
| RMSE            | LocIG+Reliability | Geometry             | 911 |       73 |  0.0070 | -0.0556 |  0.0817 |               0.8856 |   1.0000 |
| RMSE            | LocIG+Reliability | Jacobian+Reliability | 911 |       73 |  0.0289 | -0.0066 |  0.0904 |               0.4333 |   1.0000 |
| RMSE            | LocIG+Reliability | Uniform              | 911 |       73 |  0.0070 | -0.0283 |  0.0404 |               0.7286 |   1.0000 |
| Spearman fixed  | LocIG             | Jacobian             | 891 |       73 | -0.1389 | -0.1540 | -0.1247 |               0.0005 |   0.0040 |
| Spearman fixed  | LocIG             | integrated_gradients | 891 |       73 |  0.3929 |  0.3494 |  0.4367 |               0.0005 |   0.0040 |
| Spearman magsac | LocIG             | Jacobian             | 896 |       73 | -0.0223 | -0.0391 | -0.0063 |               0.0080 |   0.0400 |
| Spearman magsac | LocIG             | integrated_gradients | 896 |       73 |  0.0210 | -0.0119 |  0.0515 |               0.2069 |   0.8276 |

## 12. Computational efficiency

On the Windows CPU, the table reports per-frame median of three timed repetitions after one warm-up, summarized over all 30 pilot frames. Original measures replay from cached matches. Other methods measure refinement starting from cached masks and the original pose. Image matching and disk I/O are excluded. The timed evaluation pipeline including deletion interventions is reported separately.

| method            |   n |   mean_ms |   median_ms |   p95_ms |
|:------------------|----:|----------:|------------:|---------:|
| Confidence        |  30 |     0.356 |       0.287 |    0.811 |
| Geometry          |  30 |     1.126 |       0.906 |    2.572 |
| Jacobian          |  30 |     0.576 |       0.510 |    1.185 |
| LocIG             |  30 |     2.986 |       2.991 |    5.665 |
| LocIG+Reliability |  30 |     3.825 |       3.392 |    7.492 |
| Max-logDet        |  30 |     4.654 |       0.596 |   33.328 |
| Original          |  30 |     1.030 |       0.662 |    2.639 |

## 13. Discussion

For fixed support, moving the attribution target downstream makes matching IG a weaker comparator. A local weight derivative was more predictive of one-point displacement than finite-path allocation. Once consensus is reselected, both continuous sensitivity measures explain little of the variation. Wrong-block selection dominates the full error distribution. A 16 m correction guard limits how much a within-block change can affect errors of hundreds of metres.

## 14. Limitations

The experiment reuses V1/V2 imagery and measures distances in the archived map coordinate system. Absolute CRS was not independently established. Only ten flights are represented, and segment bootstrap intervals may understate flight-level uncertainty. Incomplete Grad-CAM and fidelity files limit auxiliary comparisons. Baseline-dependent path scores, a finite quadrature grid and very small derivatives can affect rankings. The fixed-inlier proxy and Oracle are controlled conditions. No embedded-hardware latency or live flight performance was measured.

## 15. Conclusion

The frozen candidate missed the prespecified improvement thresholds. Direct position attribution helped describe fixed-inlier geometry relative to matching IG, but the endpoint Jacobian remained stronger. We found no incremental accuracy benefit over geometric reliability alone.

## 16. References

- Mukund Sundararajan, Ankur Taly, Qiqi Yan (2017). [Axiomatic Attribution for Deep Networks](https://arxiv.org/abs/1703.01365).
- Ty Nguyen, Steven W. Chen, Shreyas S. Shivakumar, Camillo J. Taylor, Vijay Kumar (2017). [Unsupervised Deep Homography: A Fast and Robust Homography Estimation Model](https://arxiv.org/abs/1709.03966).
- Kwang Moo Yi et al. (2018). [Learning to Find Good Correspondences](https://openaccess.thecvf.com/content_cvpr_2018/papers/Yi_Learning_to_Find_CVPR_2018_paper.pdf).
- Kornia contributors (online documentation). [Weighted DLT and iteratively reweighted homography](https://kornia.readthedocs.io/en/stable/geometry.homography.html).
- Eric Brachmann et al. (2017). [DSAC – Differentiable RANSAC for Camera Localization](https://arxiv.org/abs/1611.05705).
- Eric Brachmann, Carsten Rother (2019). [Neural-Guided RANSAC: Learning Where to Sample Model Hypotheses](https://openaccess.thecvf.com/content_ICCV_2019/html/Brachmann_Neural-Guided_RANSAC_Learning_Where_to_Sample_Model_Hypotheses_ICCV_2019_paper.html).
- Paul-Edouard Sarlin et al. (2021). [Back to the Feature: Learning Robust Camera Localization from Pixels to Pose](https://openaccess.thecvf.com/content/CVPR2021/html/Sarlin_Back_to_the_Feature_Learning_Robust_Camera_Localization_From_Pixels_CVPR_2021_paper.html).
- Qiyuan He, Linlin Yang, Kerui Gu, Qiuxia Lin, Angela Yao (2023). [Analyzing and Diagnosing Pose Estimation With Attributions](https://openaccess.thecvf.com/content/CVPR2023/papers/He_Analyzing_and_Diagnosing_Pose_Estimation_With_Attributions_CVPR_2023_paper.pdf).
- Guangcong Zhang, Patricio A. Vela (2015). [Good Features to Track for Visual SLAM](https://doi.org/10.1109/CVPR.2015.7298743).
- Yipu Zhao, Patricio A. Vela (2018). [Good Feature Selection for Least Squares Pose Optimization in VO/VSLAM](https://doi.org/10.1109/IROS.2018.8593641).
- Konstantin Pakulev, Alexander Vakhitov, Gonzalo Ferrer (2025). [Good Keypoints for the Two-View Geometry Estimation Problem](https://arxiv.org/abs/2503.18767).
- Pang Wei Koh, Percy Liang (2017). [Understanding Black-box Predictions via Influence Functions](https://proceedings.mlr.press/v70/koh17a.html).
- Xudong Lu et al. (2025). [GLEAM: Learning to Match and Explain in Cross-View Geo-Localization](https://arxiv.org/abs/2509.07450).
- Zimin Xia, Chenghao Xu, Alexandre Alahi (2026). [Loc²: Interpretable Cross-View Localization via Depth-Lifted Local Feature Matching](https://openreview.net/forum?id=2ciXKn2UlS).
- Yibin Ye, Xichao Teng, Shuo Chen, Xiaokai Song, Dongdong Guan, Qifeng Yu, Zhang Li (2026). [DECO: Depth-Guided Co-Visibility Reasoning for Low-Altitude UAV Visual Localization](https://arxiv.org/abs/2608.22289).
- Richard Hartley, Andrew Zisserman (2004). [Multiple View Geometry in Computer Vision, Second Edition](https://www.robots.ox.ac.uk/~vgg/hzbook/).
