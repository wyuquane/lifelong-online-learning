# Stage-2 critique: numerical appendix

Each experiment family is tracked by one W&B run; the run ids, local directories and URLs are in `wandb_runs.json`.  The eight aggregate runs were synced to W&B; the per-configuration JSON records under `results/critique/` are the primary record.

## E9 — theorem surrogate versus deployed error

`ACE` is the paper's metric (0/1 for classification, absolute for regression).  `deployed` is the current loss of the mixed prediction; `committee` is the Jensen-weighted loss of the two components; `surrogate` is the theorem's `alpha * e_meta + (1-alpha) * l_current`; `bound/m` is the proof reading of Theorem 1 per observation.  `AUC` is the probability that a higher per-sample loss ranks a sample with a deployed error above one without it; 0.5 is chance.

### Classification

| dataset   | method   | meta_loss     | ACE          | deployed     | committee    | surrogate         | bound/m           | surrogate/ACE    | bound/ACE        | bound/trivial   | surrogate AUC   | frac e>1      | beta e2/e       | regret/bound   | bound coverage   |
|:----------|:---------|:--------------|:-------------|:-------------|:-------------|:------------------|:------------------|:-----------------|:-----------------|:----------------|:----------------|:--------------|:----------------|:---------------|:-----------------|
| syn1      | aklo     | hinge         | 17.09 ± 2.17 | 6.62 ± 2.12  | 8.58 ± 2.16  | 8.58 ± 2.16       | 18.06 ± 2.33      | 50.2 ± 10.6      | 106.6 ± 15.1     | 18.1 ± 2.3      | 0.956 ± 0.007   | 0.129 ± 0.028 | 38.0 ± 7.6      | 7.8 ± 0.8      | 1.000 ± 0.000    |
| syn1      | aklo     | squared       | 23.40 ± 2.90 | 6.39 ± 2.05  | 8.73 ± 2.06  | 2565.47 ± 1453.90 | 2382.24 ± 1467.10 | 10972.9 ± 6086.4 | 10171.7 ± 6152.3 | 2382.2 ± 1467.1 | 0.396 ± 0.046   | 0.948 ± 0.006 | 3894.4 ± 1668.9 | 1085.4 ± 257.1 | 0.051 ± 0.056    |
| syn1      | itol     | n/a (no meta) | 37.49 ± 1.51 | 54.69 ± 3.79 | 54.69 ± 3.79 | 54.69 ± 3.79      | nan               | 145.9 ± 8.5      | nan              | nan             | 1.000 ± 0.000   | 0.000 ± 0.000 | nan             | 0.0 ± 0.0      | nan              |
| syn2      | aklo     | hinge         | 16.86 ± 3.23 | 3.67 ± 1.93  | 5.04 ± 2.00  | 5.04 ± 2.00       | 12.08 ± 2.50      | 29.2 ± 7.4       | 71.9 ± 7.6       | 12.1 ± 2.5      | 0.957 ± 0.008   | 0.139 ± 0.037 | 24.8 ± 6.7      | 3.6 ± 0.6      | 1.000 ± 0.000    |
| syn2      | aklo     | squared       | 42.24 ± 4.87 | 7.63 ± 2.36  | 9.33 ± 2.45  | 640.65 ± 521.96   | 637.67 ± 529.47   | 1473.1 ± 1071.8  | 1465.3 ± 1088.4  | 637.7 ± 529.5   | 0.542 ± 0.023   | 0.942 ± 0.005 | 951.1 ± 573.0   | 104.8 ± 38.7   | 0.341 ± 0.140    |
| syn2      | itol     | n/a (no meta) | 38.40 ± 1.45 | 35.48 ± 1.17 | 35.48 ± 1.17 | 35.48 ± 1.17      | nan               | 92.4 ± 0.8       | nan              | nan             | 1.000 ± 0.000   | 0.000 ± 0.000 | nan             | 0.0 ± 0.0      | nan              |

### Regression

| dataset   | method   | meta_loss     | ACE         | deployed    | committee   | surrogate   | bound/m     | surrogate/ACE   | bound/ACE   | bound/trivial   | frac e>1      | bound coverage   |
|:----------|:---------|:--------------|:------------|:------------|:------------|:------------|:------------|:----------------|:------------|:----------------|:--------------|:-----------------|
| syn3      | aklo     | squared       | 1.43 ± 0.36 | 1.43 ± 0.36 | 1.70 ± 0.38 | 4.69 ± 2.80 | 5.01 ± 2.93 | 3.0 ± 1.3       | 3.2 ± 1.3   | 4.5 ± 2.7       | 0.462 ± 0.105 | 0.835 ± 0.149    |
| syn3      | itol     | n/a (no meta) | 7.90 ± 0.38 | 7.90 ± 0.38 | 7.90 ± 0.38 | 7.90 ± 0.38 | nan         | 1.0 ± 0.0       | nan         | nan             | 0.469 ± 0.013 | nan              |
| syn4      | aklo     | squared       | 1.43 ± 0.33 | 1.43 ± 0.33 | 1.62 ± 0.34 | 4.22 ± 2.09 | 4.46 ± 2.15 | 2.8 ± 0.9       | 2.9 ± 0.9   | 3.7 ± 1.8       | 0.504 ± 0.087 | 0.922 ± 0.082    |
| syn4      | itol     | n/a (no meta) | 5.17 ± 0.02 | 5.17 ± 0.02 | 5.17 ± 0.02 | 5.17 ± 0.02 | nan         | 1.0 ± 0.0       | nan         | nan             | 0.511 ± 0.006 | nan              |

### E9 confidence bins

Mỗi dòng so sánh decile tự tin thấp nhất (bin 0), ACE thấp nhất trong 10 decile, và decile cao nhất (bin 9).  `ACE` là sai số thật; `CE` là loss của định lý.

| dataset   | meta_loss   | ACE low   | ACE min   | ACE high   |   CE low |   CE high |
|:----------|:------------|:----------|:----------|:-----------|---------:|----------:|
| syn1      | hinge       | 43.10%    | 5.71%     | 22.29%     |     4.42 |     42.73 |
| syn1      | squared     | 38.49%    | 9.71%     | 22.78%     |     6.69 |  21537.3  |
| syn2      | hinge       | 41.80%    | 7.73%     | 16.82%     |     2.96 |     17.02 |
| syn2      | squared     | 41.88%    | 40.16%    | 42.80%     |     4.81 |   4013.4  |

### E9 bound anatomy

| dataset   | meta_loss   | expert share   | current share   | regret share   |   bound/m | ACE    |
|:----------|:------------|:---------------|:----------------|:---------------|----------:|:-------|
| syn1      | hinge       | 24.25%         | 0.001%          | 75.75%         |     18.06 | 17.19% |
| syn1      | squared     | 99.43%         | 0.000%          | 0.57%          |   2382.24 | 23.46% |
| syn2      | hinge       | 22.14%         | 0.002%          | 77.85%         |     12.08 | 16.97% |
| syn2      | squared     | 98.52%         | 0.000%          | 1.48%          |    637.67 | 42.25% |

## E10 — horizon and theorem-faithful schedule

`horizon_scale` multiplies the true `m_t` in the epsilon schedule.  A correct anytime algorithm should not need the true value.  The theorem-faithful run projects onto `||w|| <= R`, uses `eta_i = 1/(i lambda)` and a bounded (`clipped_squared`) meta loss.

### Horizon mismatch

**Classification**

| dataset   | meta_loss   |   extra_horizon_scale | ACE          | surrogate         | epsilon       |
|:----------|:------------|----------------------:|:-------------|:------------------|:--------------|
| syn1      | hinge       |                  0.25 | 17.18 ± 1.81 | 8.58 ± 2.01       | 0.234 ± 0.000 |
| syn1      | hinge       |                  0.5  | 17.12 ± 1.74 | 8.56 ± 2.00       | 0.167 ± 0.000 |
| syn1      | hinge       |                  1    | 17.08 ± 1.72 | 8.53 ± 2.00       | 0.120 ± 0.000 |
| syn1      | hinge       |                  2    | 17.03 ± 1.72 | 8.50 ± 1.99       | 0.087 ± 0.000 |
| syn1      | hinge       |                  4    | 16.94 ± 1.59 | 8.47 ± 1.97       | 0.065 ± 0.000 |
| syn1      | squared     |                  0.25 | 23.88 ± 2.87 | 2557.26 ± 1379.69 | 0.234 ± 0.000 |
| syn1      | squared     |                  0.5  | 23.88 ± 2.87 | 2557.21 ± 1379.67 | 0.167 ± 0.000 |
| syn1      | squared     |                  1    | 23.89 ± 2.88 | 2557.15 ± 1379.65 | 0.120 ± 0.000 |
| syn1      | squared     |                  2    | 23.89 ± 2.88 | 2557.07 ± 1379.62 | 0.087 ± 0.000 |
| syn1      | squared     |                  4    | 23.90 ± 2.88 | 2556.98 ± 1379.60 | 0.065 ± 0.000 |

**Regression**

| dataset   | meta_loss   |   extra_horizon_scale | ACE         | surrogate   | epsilon       |
|:----------|:------------|----------------------:|:------------|:------------|:--------------|
| syn3      | hinge       |                  0.25 | 2.17 ± 0.31 | 1.40 ± 0.17 | 0.234 ± 0.000 |
| syn3      | hinge       |                  0.5  | 2.21 ± 0.33 | 1.40 ± 0.17 | 0.167 ± 0.000 |
| syn3      | hinge       |                  1    | 2.25 ± 0.34 | 1.41 ± 0.17 | 0.120 ± 0.000 |
| syn3      | hinge       |                  2    | 2.30 ± 0.36 | 1.41 ± 0.17 | 0.087 ± 0.000 |
| syn3      | hinge       |                  4    | 2.35 ± 0.37 | 1.42 ± 0.16 | 0.065 ± 0.000 |
| syn3      | squared     |                  0.25 | 1.64 ± 0.30 | 5.86 ± 2.35 | 0.234 ± 0.000 |
| syn3      | squared     |                  0.5  | 1.63 ± 0.30 | 5.84 ± 2.34 | 0.167 ± 0.000 |
| syn3      | squared     |                  1    | 1.63 ± 0.30 | 5.81 ± 2.33 | 0.120 ± 0.000 |
| syn3      | squared     |                  2    | 1.62 ± 0.29 | 5.79 ± 2.32 | 0.087 ± 0.000 |
| syn3      | squared     |                  4    | 1.61 ± 0.29 | 5.76 ± 2.31 | 0.065 ± 0.000 |

### Projection radius R

**Classification**

| dataset   | meta_loss       |   extra_R | ACE          | bound/m      | bound/ACE   | coverage      |
|:----------|:----------------|----------:|:-------------|:-------------|:------------|:--------------|
| syn1      | clipped_squared |         1 | 37.03 ± 1.40 | 0.88 ± 0.01  | 2.4 ± 0.1   | 1.000 ± 0.000 |
| syn1      | clipped_squared |         2 | 36.56 ± 1.57 | 1.17 ± 0.02  | 3.2 ± 0.1   | 1.000 ± 0.000 |
| syn1      | clipped_squared |         5 | 35.00 ± 2.94 | 2.07 ± 0.03  | 6.0 ± 0.6   | 1.000 ± 0.000 |
| syn1      | clipped_squared |        10 | 34.09 ± 3.74 | 3.55 ± 0.09  | 10.5 ± 0.9  | 1.000 ± 0.000 |
| syn1      | clipped_squared |        25 | 39.67 ± 5.07 | 7.90 ± 0.12  | 20.2 ± 2.4  | 1.000 ± 0.000 |
| syn1      | clipped_squared |        45 | 44.21 ± 3.96 | 13.64 ± 0.17 | 31.1 ± 3.0  | 1.000 ± 0.000 |
| syn1      | squared         |         1 | 31.10 ± 1.45 | 1.27 ± 0.04  | 4.1 ± 0.1   | 1.000 ± 0.000 |

**Regression**

| dataset   | meta_loss       |   extra_R | ACE         | bound/m      | bound/ACE   | coverage      |
|:----------|:----------------|----------:|:------------|:-------------|:------------|:--------------|
| syn3      | clipped_squared |         1 | 1.01 ± 0.02 | 1.05 ± 0.01  | 1.0 ± 0.0   | 1.000 ± 0.000 |
| syn3      | clipped_squared |         2 | 1.00 ± 0.03 | 1.31 ± 0.02  | 1.3 ± 0.0   | 1.000 ± 0.000 |
| syn3      | clipped_squared |         5 | 1.02 ± 0.05 | 2.13 ± 0.03  | 2.1 ± 0.1   | 1.000 ± 0.000 |
| syn3      | clipped_squared |        10 | 1.12 ± 0.10 | 3.55 ± 0.05  | 3.2 ± 0.3   | 1.000 ± 0.000 |
| syn3      | clipped_squared |        25 | 1.69 ± 0.21 | 7.84 ± 0.14  | 4.7 ± 0.6   | 1.000 ± 0.000 |
| syn3      | clipped_squared |        45 | 2.37 ± 0.44 | 13.53 ± 0.21 | 5.8 ± 0.9   | 1.000 ± 0.000 |

### Ablation A–F (derived from factorial, 10 seeds)

| Biến thể              | ACE    | bound/m   | coverage   |
|:----------------------|:-------|:----------|:-----------|
| A. Section6 · squared | 23.40% | —         | —          |
| B. Section6 · clipped | 48.50% | —         | —          |
| F. Section6 · hinge   | 17.09% | —         | —          |
| C. Theorem · squared  | 31.25% | 1.27      | 1.00       |
| D. Theorem · clipped  | 37.04% | 0.88      | 1.00       |
| E. Theorem · hinge    | 35.51% | 1.18      | 1.00       |

A–F được suy trực tiếp từ các ô factorial đã sửa $m_t=100$; F là Section6-hinge, không nằm trong tổng Shapley. Bound/coverage chỉ áp dụng cho C–E; A/B/F không chiếu nên bound tại $R=1$ không có hiệu lực.

### E10 factorial — Shapley (syn1)

| Yếu tố       |   Shapley (điểm ACE) |   Độ lệch chuẩn |
|:-------------|---------------------:|----------------:|
| Chiếu R      |                 5.82 |            0.59 |
| λ            |                10.61 |            1.48 |
| Lịch η       |               -13.29 |            3.16 |
| Loss bị chặn |                10.51 |            1.57 |

Baseline = 23.40% ACE; full theorem = 37.04% ACE; tổng Shapley = +13.64 điểm.

### E10 factorial — Trade-off candidates

| Cấu hình                        | ACE    |   bound/m |   coverage |
|:--------------------------------|:-------|----------:|-----------:|
| baseline                        | 23.40% |   2369.09 |       0.01 |
| full theorem                    | 37.04% |      0.88 |       1    |
| ACE thấp nhất (coverage 100%)   | 20.14% |      1.24 |       1    |
| bound chặt nhất (coverage 100%) | 37.04% |      0.88 |       1    |

## E11 — AKLOMS cover, restarts and runtime

| dataset   | meta_loss   |   extra_tau | extra_restart   | ACE          | cover ratio   | C1.2 / CE   | T1 / CE     | restarts    | cover s         |
|:----------|:------------|------------:|:----------------|:-------------|:--------------|:------------|:------------|:------------|:----------------|
| syn1      | hinge       |         0   | False           | 17.08 ± 1.72 | 0.980 ± 0.000 | nan         | 3.25 ± 0.55 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn1      | hinge       |         0   | True            | 17.08 ± 1.72 | 0.980 ± 0.000 | nan         | 3.25 ± 0.55 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn1      | hinge       |         0.1 | False           | 17.16 ± 1.79 | 0.980 ± 0.000 | 6.08 ± 0.39 | 2.92 ± 0.33 | 0.97 ± 0.01 | 0.0022 ± 0.0005 |
| syn1      | hinge       |         0.1 | True            | 17.16 ± 1.78 | 0.980 ± 0.000 | 6.05 ± 0.38 | 2.92 ± 0.33 | 0.97 ± 0.01 | 0.0022 ± 0.0006 |
| syn1      | hinge       |         1   | False           | 17.19 ± 1.79 | 0.980 ± 0.000 | 6.44 ± 0.45 | 2.92 ± 0.33 | 1.06 ± 0.04 | 0.0022 ± 0.0006 |
| syn1      | hinge       |         1   | True            | 17.20 ± 1.78 | 0.980 ± 0.000 | 6.44 ± 0.45 | 2.81 ± 0.28 | 1.06 ± 0.04 | 0.0024 ± 0.0005 |
| syn1      | hinge       |        10   | False           | 17.44 ± 1.70 | 0.949 ± 0.004 | nan         | nan         | 1.36 ± 0.13 | 0.0023 ± 0.0005 |
| syn1      | hinge       |        10   | True            | 17.58 ± 1.76 | 0.949 ± 0.004 | nan         | nan         | 1.36 ± 0.13 | 0.0033 ± 0.0011 |
| syn1      | hinge       |       100   | False           | 27.09 ± 3.07 | 0.509 ± 0.053 | nan         | nan         | 1.05 ± 0.06 | 0.0025 ± 0.0005 |
| syn1      | hinge       |       100   | True            | 27.11 ± 3.02 | 0.509 ± 0.053 | nan         | nan         | 1.05 ± 0.06 | 0.0025 ± 0.0004 |
| syn1      | squared     |         0   | False           | 23.89 ± 2.88 | 0.980 ± 0.000 | nan         | 0.80 ± 0.03 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn1      | squared     |         0   | True            | 23.89 ± 2.88 | 0.980 ± 0.000 | nan         | 0.80 ± 0.03 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn1      | squared     |         0.1 | False           | 23.83 ± 2.87 | 0.980 ± 0.000 | 0.75 ± 0.06 | 0.73 ± 0.05 | 0.97 ± 0.01 | 0.0020 ± 0.0002 |
| syn1      | squared     |         0.1 | True            | 23.84 ± 2.88 | 0.980 ± 0.000 | 0.75 ± 0.06 | 0.73 ± 0.05 | 0.97 ± 0.01 | 0.0024 ± 0.0006 |
| syn1      | squared     |         1   | False           | 23.82 ± 2.86 | 0.980 ± 0.000 | 0.76 ± 0.06 | 0.73 ± 0.05 | 1.06 ± 0.04 | 0.0024 ± 0.0006 |
| syn1      | squared     |         1   | True            | 23.80 ± 2.86 | 0.980 ± 0.000 | 0.75 ± 0.06 | 0.73 ± 0.05 | 1.06 ± 0.04 | 0.0024 ± 0.0004 |
| syn1      | squared     |        10   | False           | 24.03 ± 3.09 | 0.949 ± 0.004 | nan         | nan         | 1.36 ± 0.13 | 0.0023 ± 0.0004 |
| syn1      | squared     |        10   | True            | 23.98 ± 2.90 | 0.949 ± 0.004 | nan         | nan         | 1.36 ± 0.13 | 0.0023 ± 0.0004 |
| syn1      | squared     |       100   | False           | 33.47 ± 2.76 | 0.509 ± 0.053 | nan         | nan         | 1.05 ± 0.06 | 0.0029 ± 0.0007 |
| syn1      | squared     |       100   | True            | 33.50 ± 2.77 | 0.509 ± 0.053 | nan         | nan         | 1.05 ± 0.06 | 0.0022 ± 0.0003 |
| syn2      | hinge       |         0   | False           | 18.24 ± 3.72 | 0.980 ± 0.000 | nan         | 3.56 ± 0.27 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn2      | hinge       |         0   | True            | 18.24 ± 3.72 | 0.980 ± 0.000 | nan         | 3.56 ± 0.27 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn2      | hinge       |         0.1 | False           | 18.44 ± 3.92 | 0.980 ± 0.000 | 8.23 ± 0.73 | 3.06 ± 0.21 | 0.98 ± 0.02 | 0.0024 ± 0.0005 |
| syn2      | hinge       |         0.1 | True            | 18.46 ± 3.92 | 0.980 ± 0.000 | 8.17 ± 0.69 | 3.03 ± 0.22 | 0.98 ± 0.02 | 0.0025 ± 0.0006 |
| syn2      | hinge       |         1   | False           | 18.46 ± 3.89 | 0.980 ± 0.001 | 8.83 ± 0.80 | 3.03 ± 0.17 | 1.18 ± 0.12 | 0.0024 ± 0.0006 |
| syn2      | hinge       |         1   | True            | 18.56 ± 3.83 | 0.980 ± 0.001 | 8.50 ± 0.61 | 2.94 ± 0.17 | 1.18 ± 0.12 | 0.0022 ± 0.0006 |
| syn2      | hinge       |        10   | False           | 18.99 ± 3.91 | 0.930 ± 0.010 | nan         | nan         | 1.84 ± 0.23 | 0.0023 ± 0.0005 |
| syn2      | hinge       |        10   | True            | 19.43 ± 3.89 | 0.930 ± 0.010 | nan         | nan         | 1.84 ± 0.23 | 0.0023 ± 0.0004 |
| syn2      | hinge       |       100   | False           | 40.04 ± 4.23 | 0.312 ± 0.037 | nan         | nan         | 1.44 ± 0.07 | 0.0020 ± 0.0005 |
| syn2      | hinge       |       100   | True            | 40.19 ± 4.35 | 0.312 ± 0.037 | nan         | nan         | 1.44 ± 0.07 | 0.0020 ± 0.0003 |
| syn2      | squared     |         0   | False           | 44.94 ± 4.29 | 0.980 ± 0.000 | nan         | 0.98 ± 0.02 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn2      | squared     |         0   | True            | 44.94 ± 4.29 | 0.980 ± 0.000 | nan         | 0.98 ± 0.02 | 0.00 ± 0.00 | 0.0000 ± 0.0000 |
| syn2      | squared     |         0.1 | False           | 44.95 ± 4.34 | 0.980 ± 0.000 | 0.90 ± 0.04 | 0.86 ± 0.04 | 0.98 ± 0.02 | 0.0020 ± 0.0004 |
| syn2      | squared     |         0.1 | True            | 44.93 ± 4.31 | 0.980 ± 0.000 | 0.90 ± 0.04 | 0.86 ± 0.04 | 0.98 ± 0.02 | 0.0027 ± 0.0006 |
| syn2      | squared     |         1   | False           | 44.95 ± 4.33 | 0.980 ± 0.001 | 0.89 ± 0.03 | 0.85 ± 0.03 | 1.18 ± 0.12 | 0.0025 ± 0.0003 |
| syn2      | squared     |         1   | True            | 44.93 ± 4.28 | 0.980 ± 0.001 | 0.89 ± 0.04 | 0.85 ± 0.03 | 1.18 ± 0.12 | 0.0024 ± 0.0005 |
| syn2      | squared     |        10   | False           | 45.59 ± 4.87 | 0.930 ± 0.010 | nan         | nan         | 1.84 ± 0.23 | 0.0021 ± 0.0004 |
| syn2      | squared     |        10   | True            | 45.10 ± 4.77 | 0.930 ± 0.010 | nan         | nan         | 1.84 ± 0.23 | 0.0017 ± 0.0002 |
| syn2      | squared     |       100   | False           | 45.76 ± 5.91 | 0.312 ± 0.037 | nan         | nan         | 1.44 ± 0.07 | 0.0020 ± 0.0004 |
| syn2      | squared     |       100   | True            | 45.71 ± 5.97 | 0.312 ± 0.037 | nan         | nan         | 1.44 ± 0.07 | 0.0019 ± 0.0004 |

### Prediction-space cover versus loss-space packing

| dataset   | meta_loss   |   tau |   prediction_cover |   prediction_packing_2tau |   loss_packing_2tau |   close_but_loss_far |
|:----------|:------------|------:|-------------------:|--------------------------:|--------------------:|---------------------:|
| syn1      | hinge       |   0.1 |               25.5 |                      25.5 |                25.5 |                0     |
| syn1      | hinge       |   1   |               25.5 |                      25.5 |                25.2 |                0     |
| syn1      | hinge       |  10   |               24.6 |                      19.9 |                16.9 |                0     |
| syn1      | hinge       | 100   |               11.8 |                       3.9 |                 3.1 |                0     |
| syn1      | squared     |   0.1 |               25.5 |                      25.5 |                25.5 |                0     |
| syn1      | squared     |   1   |               25.5 |                      25.5 |                25.5 |                0     |
| syn1      | squared     |  10   |               24.6 |                      19.9 |                25.5 |                0.017 |
| syn1      | squared     | 100   |               11.8 |                       3.9 |                25.5 |                0.457 |
| syn2      | hinge       |   0.1 |               25.5 |                      25.5 |                25.5 |                0     |
| syn2      | hinge       |   1   |               25.5 |                      25.3 |                25   |                0     |
| syn2      | hinge       |  10   |               23.7 |                      19.2 |                16.8 |                0     |
| syn2      | hinge       | 100   |                6.4 |                       3.4 |                 2.4 |                0     |
| syn2      | squared     |   0.1 |               25.5 |                      25.5 |                25.5 |                0     |
| syn2      | squared     |   1   |               25.5 |                      25.3 |                25.5 |                0.001 |
| syn2      | squared     |  10   |               23.7 |                      19.2 |                25.5 |                0.02  |
| syn2      | squared     | 100   |                6.4 |                       3.4 |                25.4 |                0.548 |

### Timing (no member tracing)

| dataset   |   extra_tau | s/task        | cover ratio   | cover s         |
|:----------|------------:|:--------------|:--------------|:----------------|
| syn1      |         0   | 0.004 ± 0.001 | 0.990 ± 0.000 | 0.0000 ± 0.0000 |
| syn1      |         0.1 | 0.008 ± 0.001 | 0.990 ± 0.000 | 0.0026 ± 0.0003 |
| syn1      |         1   | 0.009 ± 0.001 | 0.990 ± 0.000 | 0.0033 ± 0.0003 |
| syn1      |        10   | 0.007 ± 0.001 | 0.950 ± 0.002 | 0.0025 ± 0.0005 |
| syn1      |       100   | 0.007 ± 0.002 | 0.504 ± 0.032 | 0.0022 ± 0.0005 |
| syn2      |         0   | 0.005 ± 0.001 | 0.990 ± 0.000 | 0.0000 ± 0.0000 |
| syn2      |         0.1 | 0.008 ± 0.001 | 0.990 ± 0.000 | 0.0030 ± 0.0005 |
| syn2      |         1   | 0.008 ± 0.002 | 0.990 ± 0.001 | 0.0027 ± 0.0009 |
| syn2      |        10   | 0.007 ± 0.002 | 0.923 ± 0.009 | 0.0025 ± 0.0006 |
| syn2      |       100   | 0.008 ± 0.001 | 0.280 ± 0.030 | 0.0025 ± 0.0004 |

## Run inventory

| experiment    |   runs | seeds   | datasets               |
|:--------------|-------:|:--------|:-----------------------|
| e9_surrogate  |    100 | 0–9     | syn1, syn2, syn3, syn4 |
| e9_confidence |     40 | 0–9     | syn1, syn2             |
| e10_horizon   |    100 | 0–4     | syn1, syn3             |
| e10_theorem   |    125 | 0–9     | syn1, syn3             |
| e10_factorial |    240 | 0–9     | syn1                   |
| e10_rsweep    |     60 | 0–9     | syn1                   |
| e11_cover     |    200 | 0–4     | syn1, syn2             |
| e11_timing    |     50 | 0–4     | syn1, syn2             |
