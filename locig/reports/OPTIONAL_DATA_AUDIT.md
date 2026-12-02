# Optional cache coverage

PARTIALLY_READY for optional historical comparisons. Full geometry readiness is reported independently.

| condition   | source               |   nonfinite_values |   readable |   unreadable |   missing |   present |
|:------------|:---------------------|-------------------:|-----------:|-------------:|----------:|----------:|
| selected    | gradcam              |                  0 |        110 |         1002 |         0 |         0 |
| selected    | xai                  |                  0 |       1112 |            0 |         0 |         0 |
| selected    | overlap_occlusion    |                  0 |         24 |            0 |      1088 |         0 |
| selected    | fidelity_full        |                  0 |        211 |          901 |         0 |         0 |
| selected    | Qwen3-VL-2B-Instruct |                  0 |       1112 |            0 |         0 |         0 |
| selected    | Qwen3-VL-4B-Instruct |                  0 |       1112 |            0 |         0 |         0 |
| selected    | Qwen3-VL-8B-Instruct |                  0 |       1112 |            0 |         0 |         0 |
| selected    | ablation_full        |                  0 |       1112 |            0 |         0 |         0 |
| oracle      | gradcam              |                  0 |        200 |            0 |         0 |         0 |
| oracle      | xai                  |                  0 |        200 |            0 |         0 |         0 |
| oracle      | overlap_occlusion    |                  0 |        200 |            0 |         0 |         0 |
| oracle      | fidelity_full        |                  0 |          0 |            0 |       200 |         0 |
| oracle      | Qwen3-VL-2B-Instruct |                  0 |        200 |            0 |         0 |         0 |
| oracle      | Qwen3-VL-4B-Instruct |                  0 |        200 |            0 |         0 |         0 |
| oracle      | Qwen3-VL-8B-Instruct |                  0 |          0 |            0 |       200 |         0 |
| oracle      | ablation_full        |                  0 |        200 |            0 |         0 |         0 |
| selected    | standalone NPY       |                  0 |          0 |            0 |         0 |         0 |
| oracle      | standalone NPY       |                  0 |          0 |            0 |         0 |         0 |