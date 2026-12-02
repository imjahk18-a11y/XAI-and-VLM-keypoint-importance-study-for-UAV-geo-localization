# Limitations

The experiment reuses V1/V2 imagery and measures distances in the archived map coordinate system. Absolute CRS was not independently established. Only ten flights are represented, and segment bootstrap intervals may understate flight-level uncertainty. Incomplete Grad-CAM and fidelity files limit auxiliary comparisons. Baseline-dependent path scores, a finite quadrature grid and very small derivatives can affect rankings. The fixed-inlier proxy and Oracle are controlled conditions. No embedded-hardware latency or live flight performance was measured.

Both quadrature and eigengap checks are finite numerical diagnostics. Very small nonzero ranks can contribute to correlations. Failed candidates retain original predictions; fallback is reported separately. Stored keypoint and XAI outputs measure cached behavior only. The 16 m shift guard constrains the achievable correction.
