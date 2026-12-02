| metric          | A                 | B                    |   n |   scenes |      delta |      lo95 |       hi95 |   p_cluster_signflip |   p_holm |
|:----------------|:------------------|:---------------------|----:|---------:|-----------:|----------:|-----------:|---------------------:|---------:|
| RMSE            | LocIG+Reliability | Original             | 911 |       73 |  0.14597   |  0.043506 |  0.25664   |           0.0064968  | 0.038981 |
| RMSE            | LocIG+Reliability | Geometry             | 911 |       73 |  0.0069732 | -0.055629 |  0.081726  |           0.88556    | 1        |
| RMSE            | LocIG+Reliability | Jacobian+Reliability | 911 |       73 |  0.028926  | -0.006595 |  0.090362  |           0.43328    | 1        |
| RMSE            | LocIG+Reliability | Uniform              | 911 |       73 |  0.0070184 | -0.028341 |  0.040446  |           0.72864    | 1        |
| Spearman fixed  | LocIG             | Jacobian             | 891 |       73 | -0.13892   | -0.154    | -0.12469   |           0.00049975 | 0.003998 |
| Spearman fixed  | LocIG             | integrated_gradients | 891 |       73 |  0.39285   |  0.34937  |  0.43673   |           0.00049975 | 0.003998 |
| Spearman magsac | LocIG             | Jacobian             | 896 |       73 | -0.022297  | -0.039073 | -0.0062971 |           0.007996   | 0.03998  |
| Spearman magsac | LocIG             | integrated_gradients | 896 |       73 |  0.021016  | -0.0119   |  0.051505  |           0.2069     | 0.82759  |