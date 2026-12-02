# Replication of historical summaries

The V2 tables give IG correlations of 0.382466 with matching utility and 0.008450 with signed position utility. Correlation between utilities is -0.002890. Same-frame contrasts and historical CIs follow.

| hypothesis   | description            | estimand                                                      | status              |       effect |        lo95 |        hi95 |    n |
|:-------------|:-----------------------|:--------------------------------------------------------------|:--------------------|-------------:|------------:|------------:|-----:|
| H1           | Target mismatch        | Matching minus localization Spearman (IG)                     | PARTIALLY_SUPPORTED |  0.373601    |  0.344596   |  0.399908   | 1089 |
| H2           | Geometric verification | Association of inlier-set turnover with absolute error change | PARTIALLY_SUPPORTED |  0.320407    |  0.291207   |  0.348377   | 1076 |
| H3           | Spatial redundancy     | Density within 0.10 query widths vs absolute utility          | INCONCLUSIVE        |  0.000601968 | -0.0197969  |  0.0211204  | 1070 |
| H4           | Non-additivity         | Mean absolute pair interaction (m)                            | SUPPORTED           | 25.773       | 19.0559     | 33.2994     |  200 |
| H5           | Score resolution       | Five-bin minus continuous IG Spearman                         | PARTIALLY_SUPPORTED | -0.00173984  | -0.00552381 |  0.00215661 | 1089 |
| H6           | Metric sensitivity     | Displacement minus signed utility Spearman (IG)               | INCONCLUSIVE        | -0.0227949   | -0.0513638  |  0.0048403  | 1089 |

| gt_in_selected_block   |   size |   <lambda_0> |
|:-----------------------|-------:|-------------:|
| False                  |    955 |     597.091  |
| True                   |    157 |      36.3004 |

|   frames |   center_inside |   positive_nominal_overlap |   max_block_roundtrip_px |   max_relative_gps_check_px |   pixels_per_metre |
|---------:|----------------:|---------------------------:|-------------------------:|----------------------------:|-------------------:|
|     1112 |             157 |                        206 |                  0.00504 |                    0.216623 |                  4 |