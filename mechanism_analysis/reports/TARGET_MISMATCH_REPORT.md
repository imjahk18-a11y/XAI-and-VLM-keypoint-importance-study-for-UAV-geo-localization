# TARGET MISMATCH REPORT

IG의 매칭 효용 상관과 부호 있는 위치 효용 상관의 짝차이는 0.3736 [0.3446, 0.3999], n=1089였다. 매칭 효용 자체와 위치 효용의 상관은 -0.0029 [-0.0242, 0.0182], n=1089였다. 30% 제거에서 IG−무작위 오차 변화는 33.5485 [-67.4001, 185.1192], n=1112 m (Holm p=0.00182)였다. 집단 평균의 크기만으로 제거 순위의 우월성을 판단할 수 없다.

| condition   | method               | target       | measure   |    mean |   median |    lo95 |   hi95 |    n |   missing |   scenes |
|:------------|:---------------------|:-------------|:----------|--------:|---------:|--------:|-------:|-----:|----------:|---------:|
| A           | integrated_gradients | signed       | rho       |  0.0084 |   0.0091 | -0.0089 | 0.0271 | 1089 |        23 |       92 |
| A           | integrated_gradients | absolute     | rho       | -0.0059 |  -0.0151 | -0.0268 | 0.0147 | 1089 |        23 |       92 |
| A           | integrated_gradients | displacement | rho       | -0.0143 |  -0.0183 | -0.0364 | 0.0071 | 1089 |        23 |       92 |
| A           | integrated_gradients | matching     | rho       |  0.3825 |   0.3913 |  0.3608 | 0.4023 | 1092 |        20 |       92 |
| A           | integrated_gradients | projection   | rho       | -0.0165 |  -0.0084 | -0.0366 | 0.0026 | 1089 |        23 |       92 |
| A           | integrated_gradients | penalty50    | rho       |  0.0089 |   0.0096 | -0.0082 | 0.0273 | 1089 |        23 |       92 |
