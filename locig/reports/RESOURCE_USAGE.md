# CPU measurements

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

| map      | split       |   n |   valid_attribution |   seconds |   mean_ms |   p95_ms |   peak_process_MiB |
|:---------|:------------|----:|--------------------:|----------:|----------:|---------:|-------------------:|
| oracle   | development |  42 |                  41 |   10.1461 |   241.574 |  526.638 |            254.602 |
| oracle   | heldout     | 158 |                 158 |   41.3077 |   261.441 |  586.267 |            254.602 |
| selected | development | 201 |                 188 |   31.2722 |   155.583 |  585.653 |            252.684 |
| selected | heldout     | 911 |                 898 |  145.457  |   159.667 |  555.551 |            254.117 |

All-method evaluation includes scoring, ranking, individual removal, and accuracy evaluation. Worker peak RSS excludes installation and separate report-generation processes.
