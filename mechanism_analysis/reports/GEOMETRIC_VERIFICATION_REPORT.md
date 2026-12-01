# GEOMETRIC VERIFICATION REPORT

고정 최소제곱·원본 inlier만의 robust·전체 후보 robust를 구분했다. inlier-only 조건은 짝지은 200장에 한정되므로 전체 평균 차이 대신 동일 영상에서 계산한 표를 해석해야 한다.

| condition   | method               | contrast                  | measure   |    mean |   median |    lo95 |    hi95 |    n |   missing |   scenes |
|:------------|:---------------------|:--------------------------|:----------|--------:|---------:|--------:|--------:|-----:|----------:|---------:|
| A           | integrated_gradients | matching_minus_signed     | effect    |  0.3736 |   0.3572 |  0.3446 |  0.3999 | 1089 |        23 |       92 |
| A           | integrated_gradients | displacement_minus_signed | effect    | -0.0228 |   0.0000 | -0.0514 |  0.0048 | 1089 |        23 |       92 |
| A           | integrated_gradients | robust_minus_fixed        | effect    | -0.0074 |  -0.0100 | -0.0345 |  0.0206 | 1083 |        29 |       92 |
| A           | integrated_gradients | inlier_robust_minus_fixed | effect    | -0.0272 |   0.0000 | -0.0507 | -0.0048 |  200 |       912 |       89 |
