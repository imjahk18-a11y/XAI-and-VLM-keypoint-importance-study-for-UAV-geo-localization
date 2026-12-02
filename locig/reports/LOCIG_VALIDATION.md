# Mathematical validation

The endpoint uses unit weights. The main positive reference is 0.2 + 0.6(1 − confidence percentile). Two farthest-point anchor starts and a three-reference average provide sensitivity checks. We integrate with 16 Gauss–Legendre nodes, checking the eigengap, projected denominator and componentwise completeness. The component sum recovers endpoint displacement along a regular path. Norms discard direction and do not satisfy this identity. An endpoint Jacobian omits the path and reference-dependent multipliers. Uniformly scaling all weights leaves the center fixed.

| case         |   autograd_max |   finite_difference_max |   completeness_max |   scale_max |
|:-------------|---------------:|------------------------:|-------------------:|------------:|
| regular      |    6.18993e-15 |             2.97814e-10 |        8.11289e-14 | 6.39488e-14 |
| outlier      |    4.05925e-15 |             6.15766e-10 |        5.45675e-14 | 1.42109e-14 |
| concentrated |    5.60966e-16 |             1.02767e-10 |        1.94165e-14 | 1.42109e-14 |
| four_point   |    6.40456e-14 |             6.04011e-10 |        2.17243e-13 | 2.70006e-13 |

Pilot counts include 30 frames, 27 had a valid original pose and path.

| reference   |   steps |   attempts |   valid |   mean_ms |   max_component_residual_m |   mean_vector_norm_m |
|:------------|--------:|-----------:|--------:|----------:|---------------------------:|---------------------:|
| anchor      |       8 |         27 |      27 |  0.932796 |                1.93725e-06 |             0.23177  |
| anchor      |      16 |         27 |      27 |  1.70903  |                1.34888e-11 |             0.23177  |
| anchor      |      32 |         27 |      27 |  3.25888  |                1.43556e-11 |             0.23177  |
| anchor      |      64 |         27 |      27 |  6.12459  |                1.41138e-11 |             0.23177  |
| confidence  |       8 |         27 |      27 |  0.946207 |                1.19677e-06 |             0.234453 |
| confidence  |      16 |         27 |      27 |  1.58093  |                3.8667e-11  |             0.234453 |
| confidence  |      32 |         27 |      27 |  2.94816  |                3.93024e-11 |             0.234453 |
| confidence  |      64 |         27 |      27 |  6.08186  |                3.65842e-11 |             0.234453 |
| multi       |       8 |         27 |      27 |  2.73978  |                4.78555e-06 |             0.235973 |
| multi       |      16 |         27 |      27 |  4.93276  |                7.71441e-11 |             0.235973 |
| multi       |      32 |         27 |      27 |  9.92816  |                7.46432e-11 |             0.235973 |
| multi       |      64 |         27 |      27 | 18.336    |                7.76519e-11 |             0.235973 |
