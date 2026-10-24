# SG-3 recognition by condition

Source: `results/verified/all_predictions.csv` (128 probes, threshold 0.363 cosine)

Our classroom faces are 23-65 px wide (SG-1, Lab 6). Rows below 48 px are the
ones that decide whether this system can work at all.

| Condition | n | known | unknown | accuracy | FAR | FRR | wrong identity |
|---|---|---|---|---|---|---|---|
| tilt20_48px | 16 | 7 | 9 | 0.750 | 0.333 | 0.143 | 0 |
| blur_48px | 16 | 7 | 9 | 0.812 | 0.333 | 0.000 | 0 |
| size_112px | 16 | 7 | 9 | 0.812 | 0.333 | 0.000 | 0 |
| size_64px | 16 | 7 | 9 | 0.812 | 0.333 | 0.000 | 0 |
| size_48px | 16 | 7 | 9 | 0.875 | 0.222 | 0.000 | 0 |
| size_40px | 16 | 7 | 9 | 0.812 | 0.333 | 0.000 | 0 |
| size_32px | 16 | 7 | 9 | 0.812 | 0.333 | 0.000 | 0 |
| size_24px | 16 | 7 | 9 | 0.750 | 0.444 | 0.000 | 0 |

## Threshold sweep (all conditions pooled)

Chosen on the validation split only. FAR is the error that matters: a stranger
given a student's name is a false Present, which the project forbids.

| threshold | accuracy | FAR | FRR | wrong identity |
|---|---|---|---|---|
| 0.30 | 0.664 | 0.583 | 0.000 | 1 |
| 0.35 | 0.789 | 0.361 | 0.018 | 0 |
| 0.40 | 0.875 | 0.208 | 0.018 | 0 |
| 0.45 | 0.914 | 0.139 | 0.018 | 0 |
| 0.50 | 0.930 | 0.056 | 0.089 | 0 |
| 0.55 | 0.914 | 0.028 | 0.161 | 0 |
| 0.60 | 0.836 | 0.000 | 0.375 | 0 |
| 0.65 | 0.742 | 0.000 | 0.589 | 0 |
| 0.70 | 0.641 | 0.000 | 0.821 | 0 |
| 0.75 | 0.609 | 0.000 | 0.893 | 0 |

**Lowest threshold with FAR <= 1%: 0.6**
(lower threshold = fewer students wrongly rejected, so we want the lowest one
that still keeps strangers out).

