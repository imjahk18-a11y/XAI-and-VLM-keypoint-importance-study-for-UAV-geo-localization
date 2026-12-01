# VLM RESOLUTION REPORT

동점률은 서로 다른 두 inlier가 같은 점수를 가질 확률이다. 상수 점수는 rho 결측으로 유지한다. 프레임 내 중간순위 백분위를 등폭 2/3/5/10 구간으로 나누어 기존 동점을 보존했다. 무작위 순서와 30회 점수 재배열은 동점 민감도 통제다.

| method               |   mean |   lo95 |   hi95 |    n |
|:---------------------|-------:|-------:|-------:|-----:|
| Qwen3-VL-2B-Instruct | 0.3883 | 0.3792 | 0.3978 | 1092 |
| Qwen3-VL-4B-Instruct | 0.4594 | 0.4497 | 0.4689 | 1092 |
| Qwen3-VL-8B-Instruct | 0.6761 | 0.6561 | 0.6978 | 1092 |

| condition   | method               | cause            |   frames |
|:------------|:---------------------|:-----------------|---------:|
| A           | Qwen3-VL-2B-Instruct | baseline_failure |       20 |
| A           | Qwen3-VL-2B-Instruct | constant_rating  |        9 |
| A           | Qwen3-VL-2B-Instruct | constant_utility |        3 |
| A           | Qwen3-VL-2B-Instruct | defined          |     1080 |
| A           | Qwen3-VL-4B-Instruct | baseline_failure |       20 |
| A           | Qwen3-VL-4B-Instruct | constant_rating  |       19 |
| A           | Qwen3-VL-4B-Instruct | constant_utility |        3 |
| A           | Qwen3-VL-4B-Instruct | defined          |     1070 |
| A           | Qwen3-VL-8B-Instruct | baseline_failure |       20 |
| A           | Qwen3-VL-8B-Instruct | both_constant    |        2 |
| A           | Qwen3-VL-8B-Instruct | constant_rating  |      233 |
| A           | Qwen3-VL-8B-Instruct | constant_utility |        1 |
| A           | Qwen3-VL-8B-Instruct | defined          |      856 |
