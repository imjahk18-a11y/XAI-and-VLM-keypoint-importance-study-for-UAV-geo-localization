# Baseline replay

Selected block and rotated-image coordinates held fixed. MAGSAC uses 3 px, 2000 iterations and confidence .995. Project (128,128), add block index times 256 px, divide by 4 px/m. Failed estimates use block center. Native replay differences are retained. Experiments use the original archived mask and pose.

| condition   |   frames |   identical_masks |   cached_failures |   new_failures |   max_center_difference_m |   max_abs_cached_error_difference_m |
|:------------|---------:|------------------:|------------------:|---------------:|--------------------------:|------------------------------------:|
| oracle      |      200 |               200 |                 1 |              1 |                         0 |                         2.84217e-14 |
| selected    |     1112 |              1112 |                20 |             20 |                         0 |                         2.27374e-13 |

| condition   |   count |       mean |         std |   min |   25% |   50% |   75% |         max |
|:------------|--------:|-----------:|------------:|------:|------:|------:|------:|------------:|
| oracle      |     200 | 5.4512e-16 | 2.55671e-15 |     0 |     0 |     0 |     0 | 2.84217e-14 |
| selected    |    1112 | 1.1227e-14 | 2.88805e-14 |     0 |     0 |     0 |     0 | 2.27374e-13 |