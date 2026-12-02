# UAV 영상 위치 추정에서의 대응점 가중치 기여도와 기하학적 민감도 비교

## 1. 초록

UAV 영상에서 대응점의 가중치를 바꿀 때 추정 중심이 얼마나, 어느 방향으로 움직이는지 LocIG로 계산했다. 별도 비행의 911장에서 원본 RMSE는 475.278m, 신뢰도 결합 LocIG는 475.424m였다. 동일 영상의 RMSE 차이 95% 구간은 +0.043~+0.257m였다. Recall@20m는 양쪽 모두 8.01%였다. 고정 인라이어에서 관찰한 설명 성능 향상이 최종 정확도 개선으로 이어지지 않았다.

## 2. 서론

V1은 XAI·VLM의 특징점 순위를 비교했다. V2에서는 매칭 효용과 위치 효용의 상관이 −0.0029였다. V3는 설명 대상을 매칭 점수에서 최종 투영 좌표로 옮기고, 위치 변화에 민감한 점을 찾는 능력과 실제 정답 오차를 줄이는 능력을 각각 평가한다.

## 3. 관련 연구

IG의 경로 적분, PoseIG의 자세 설명, 미분 가능한 가중 기하 추정, Max-logDet 특징점 선택에는 선행 연구가 있다. GLEAM은 교차 시점 매칭 이유를 설명하며 Loc²는 깊이로 올린 특징점을 정렬한다. DECO는 기하학적 공동 가시성과 검출 점수를 결합한다. 이 연구의 기여는 캐시와 평가 영상을 고정한 상태에서 대응점 가중치 경로의 추가 효과를 직접 비교한 데 있다.

## 4. 문제 정식화

$$G(w)=\sum_i w_iD_i^\top D_i,\quad h(w)=v_{\min}(G(w)),\quad P(w)=\pi(H(w)c)/4.$$

$$A_i=(w_i-w_i^0)\int_0^1 \frac{\partial P(w^0+t(w-w^0))}{\partial w_i}\,dt,\qquad S_i=\|A_i\|_2.$$

Dᵢ는 Hartley 정규화를 거친 대응점 i의 두 설계행이다. 각 행에 가중치의 제곱근을 곱한 행렬에서 최소 특이벡터를 구하고 정규화를 되돌린다. P는 영상 중심 (128,128)의 투영 위치다. 지도 축척은 기존 평가와 동일한 4px/m다.

## 5. 기존 XAI의 한계

매칭 IG의 매칭 효용 상관은 0.3825, 부호 있는 위치 효용 상관은 0.0085였다. 동일 영상의 짝차이는 0.3736 [0.3446, 0.3999]였다. 인라이어 교체와 절대 오차 변화의 상관은 0.3204였고, 두 점의 결합 제거와 개별 제거 효과 합 사이 평균 절대 차이는 25.77m였다.

## 6. LocIG

목표 가중치는 1이며, 주 기준점은 0.2 + 0.6 × (1 − 신뢰도 백분위)다. 공간적으로 분산한 앵커 기준점과 복수 기준점의 벡터 평균을 비교했다. Gauss–Legendre 16점에서 경로를 적분했다. 각 성분의 기여도 합과 양 끝점의 중심 차이를 검산했다. 벡터 크기는 방향을 잃으므로 그 합에는 완전성이 적용되지 않는다. 모든 가중치의 일괄 배율은 투영을 보존한다. 끝점 Jacobian과의 차이는 경로상 기울기 변화와 대응점별 가중치 변화량에서 생긴다.

## 7. 기하 신뢰도를 반영한 재가중치

쿼리 x좌표 순서로 세 부분을 만들고 다른 부분에서 적합한 변환으로 잔차 e를 구했다. 적합 불가 시 일관성 점수를 0으로 두었다. t=1/(1+(e/3)²), 매칭 신뢰도 c, 공간 고립도 백분위 d로 r=clip[(0.2+0.8t)(0.5+0.5c)(0.75+0.25d),0.2,1]을 계산했다. u를 위치 민감도 백분위로 두고 감쇠 clip[r(1−0.8(1−r)u),0.2,1]와 강화 clip[r(1+0.8ru),0.2,1.8]를 비교했다. 개발 RMSE가 낮은 감쇠식을 동결했다. 특이해 또는 원본에서 16m를 넘는 이동에는 원래 추정값을 사용했다.

## 8. 실험 설정

전체 10개 비행 중 01·11 비행의 201장을 개발 세트로 정하고 그중 30장을 Pilot에 사용했다. 나머지 8개 비행 73개 구간 911장이 최종 평가 대상이다. Oracle 200장도 동일하게 배정하여 개발 42장과 평가 158장으로 나눴다. 1,312건의 MAGSAC++ 마스크와 투영 중심을 재현했다. 별도 평가 전에 추정 코드와 설정을 동결했다. 장면 단위 복원추출 2,000회마다 RMSE를 재계산했다. 제곱오차 짝차이에 대한 장면 단위 부호 교환 검정 등 8개 검정에 Holm 보정을 적용했다.

## 9. 설명 성능

고정 DLT에서 LocIG와 기존 IG의 공통 표본 상관 차이는 +0.3929 [0.3494, 0.4367]이었다. 전체 MAGSAC++에서 같은 차이는 +0.0210 [−0.0119, 0.0515]였다. 전체 재추정에서 Jacobian 대비 차이는 −0.0223 [−0.0391, −0.0063]이었다. 아래 표는 개별 방법의 유효 영상 평균이다. 부호 효용은 제거로 인한 정답 오차의 증가량이며, 변위는 제거 전후 예측 사이 거리다. 동일한 변위를 직접 구한 LOO를 자기 자신과의 독립 비교에서 제외했다.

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

## 10. 위치 추정 정확도

A는 전체 검색 지도, B는 정답 중심 포함, C는 미포함, D는 연구용 Oracle이다. 원본 추정 실패도 블록 중심 대체 오차로 포함했다. 최종 결합 방법의 원본 복귀율은 5.16%였다. 표에서 거리 단위는 m, 비율 단위는 0~1이다.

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

## 11. 구성요소 비교

균일 DLT를 통해 추정기 자체를 교체하는 효과를 분리했다. 기하 단독 대비 결합 방법의 RMSE 차이는 +0.0070m [−0.0556, 0.0817]였다. 이 구간으로 두 방법의 동등성을 주장할 수 없다. 신뢰도, 공간 항, 잔차 항, Jacobian, 유한 차분을 같은 후보점과 복귀 조건에서 비교했다.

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

## 12. 계산 효율

Windows CPU에서 Pilot 30장의 기하 연산을 별도로 측정했다. 영상마다 준비 실행 한 번 후 세 번 측정한 중앙값을 사용했다. 원본 시간은 대응점에서 시작하는 MAGSAC++ 재실행, 나머지는 기존 마스크와 추정값을 받은 후의 추가 연산이다. 매칭 추론, 파일 읽기, 설명 평가용 반복 제거는 이 표의 시간에서 제외했다.

| method            |   n |   mean_ms |   median_ms |   p95_ms |
|:------------------|----:|----------:|------------:|---------:|
| Confidence        |  30 |     0.356 |       0.287 |    0.811 |
| Geometry          |  30 |     1.126 |       0.906 |    2.572 |
| Jacobian          |  30 |     0.576 |       0.510 |    1.185 |
| LocIG             |  30 |     2.986 |       2.991 |    5.665 |
| LocIG+Reliability |  30 |     3.825 |       3.392 |    7.492 |
| Max-logDet        |  30 |     4.654 |       0.596 |   33.328 |
| Original          |  30 |     1.030 |       0.662 |    2.639 |

## 13. 논의

고정된 대응점 집합에서는 기하 모델의 출력과 설명 대상이 일치해 매칭 IG에 비해 개선 폭이 컸다. 그러나 단일 대응점 제거로 인라이어가 달라질 수 있는 조건에서는 상관이 작았다. 정답 중심이 블록 밖인 평가 영상의 원본 RMSE는 약 509m였다. 블록을 바꾸지 않는 16m 이내 보정이 이 오차를 해결하기는 어렵다.

## 14. 한계

V1/V2와 같은 데이터 모집단을 재사용했다. 지도 좌표에서 미터로 바꾸는 관례는 검증했으나 절대 CRS는 독립 검증하지 못했다. 비행은 10개이며 같은 비행 내 구간 상관이 신뢰구간에 영향을 줄 수 있다. Grad-CAM과 fidelity 일부 파일이 손상됐다. 경로는 이산 적분점에서 검사해 그 사이의 모든 특이성을 배제할 수 없다. 실제 비행·임베디드 장치에서 실행 시간을 측정하지 않았다.

## 15. 결론

LocIG는 고정 인라이어에서 매칭 IG보다 위치 민감도를 잘 설명했지만 Jacobian보다 낮았다. 동결한 재가중치 방법은 원본 대비 5% RMSE 개선 목표를 달성하지 못했고, 기하 신뢰도에 추가한 효과도 확인되지 않았다.

## 16. 참고문헌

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
