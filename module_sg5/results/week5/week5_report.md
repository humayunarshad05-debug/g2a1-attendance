# Week 5 SG-5 experiment report

**All attendance results below are measured on synthetic inputs.**
No real classroom, face recognition, camera, or Jetson performance is claimed.

## Question and controls

How do count, persistence, and temporal voting change false/missed attendance and confirmation delay?
All configurations use the same versioned inputs, roster, truth labels, timestamp units and metrics.
A decision is evaluated once per enrolled student per session. Present means reliable identification
during the declared session; it does not mean minimum class-duration attendance.

## Selection protocol

Selection uses development data only: minimize 5 * false attendance + missed attendance;
then maximize F1, minimize mean correct-decision delay, and use configuration name to break remaining ties.
The five-to-one error cost is an explicit engineering assumption, not the professor's marking formula.
Seed-separated holdout cases are evaluated after selection. They use the same scenario generator,
so this holdout tests reproducibility/seed variation rather than real-world generalization.

**Preliminary Week 6 candidate: `vote_60`.**

## Measured comparison

| Split | Configuration | FP | FN | Precision | Recall | F1 | Accuracy | Mean delay (s) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| development | count_n2 | 8 | 8 | 88.89% | 88.89% | 88.89% | 96.67% | 0.393 |
| development | count_n3 | 8 | 16 | 87.50% | 77.78% | 82.35% | 95.00% | 1.069 |
| development | count_n5_strict | 4 | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 1.960 |
| development | persistence_1s | 4 | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 1.593 |
| development | persistence_2s | 4 | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 2.353 |
| development | persistence_3s_strict | 4 | 24 | 92.31% | 66.67% | 77.42% | 94.17% | 3.523 |
| development | vote_60 | 4 | 20 | 92.86% | 72.22% | 81.25% | 95.00% | 2.326 |
| development | vote_80 | 4 | 20 | 92.86% | 72.22% | 81.25% | 95.00% | 2.449 |
| development | vote_90_strict | 4 | 28 | 91.67% | 61.11% | 73.33% | 93.33% | 2.495 |
| holdout | count_n2 | 4 | 4 | 88.89% | 88.89% | 88.89% | 96.67% | 0.393 |
| holdout | count_n3 | 4 | 8 | 87.50% | 77.78% | 82.35% | 95.00% | 1.069 |
| holdout | count_n5_strict | 2 | 12 | 92.31% | 66.67% | 77.42% | 94.17% | 1.960 |
| holdout | persistence_1s | 2 | 12 | 92.31% | 66.67% | 77.42% | 94.17% | 1.593 |
| holdout | persistence_2s | 2 | 12 | 92.31% | 66.67% | 77.42% | 94.17% | 2.353 |
| holdout | persistence_3s_strict | 2 | 12 | 92.31% | 66.67% | 77.42% | 94.17% | 3.523 |
| holdout | vote_60 | 2 | 10 | 92.86% | 72.22% | 81.25% | 95.00% | 2.326 |
| holdout | vote_80 | 2 | 10 | 92.86% | 72.22% | 81.25% | 95.00% | 2.449 |
| holdout | vote_90_strict | 2 | 14 | 91.67% | 61.11% | 73.33% | 93.33% | 2.495 |

Delay is reported only for correct PRESENT decisions with a known first true fresh observation.
Missed cases are counted as FN and are never assigned zero delay. Undefined rates are JSON null.

## Failure cases for the selected candidate

- `persistent_wrong_identity`: missed_attendance for S001 (truth PRESENT, output ABSENT).
- `persistent_wrong_identity`: false_attendance for S006 (truth ABSENT, output PRESENT).
- `short_visit`: missed_attendance for S001 (truth PRESENT, output ABSENT).
- `low_confidence`: missed_attendance for S001 (truth PRESENT, output ABSENT).
- `expired_evidence`: missed_attendance for S001 (truth PRESENT, output ABSENT).
- `fragmented_tracks`: missed_attendance for S001 (truth PRESENT, output ABSENT).

A persistent confident upstream misidentification can survive every rule. Temporal logic cannot
establish the correct identity when all supplied evidence is wrong. Very short visits, low-confidence
evidence and track fragmentation can cause missed attendance. Evidence stays within a track until
confirmation; this avoids pooling unrelated simultaneous tracks but can lose recall under track churn.

## Processing-time measurements

Environment: 3.9.6 on macOS-27.0.1-arm64-arm-64bit.
Times measure only engine.update(), including first-use/cold calls; JSON parsing and camera modules are excluded.
These are descriptive development-host measurements, not end-to-end FPS or a Jetson benchmark.

| Split | Configuration | Mean update (us) | P95 update (us) | Observations |
|---|---|---:|---:|---:|
| development | count_n2 | 6.264 | 52.625 | 1308 |
| development | count_n3 | 5.868 | 10.625 | 1308 |
| development | count_n5_strict | 5.535 | 5.375 | 1308 |
| development | persistence_1s | 5.724 | 5.208 | 1308 |
| development | persistence_2s | 5.703 | 5.333 | 1308 |
| development | persistence_3s_strict | 6.023 | 5.708 | 1308 |
| development | vote_60 | 7.865 | 11.958 | 1308 |
| development | vote_80 | 7.590 | 12.250 | 1308 |
| development | vote_90_strict | 7.372 | 8.625 | 1308 |
| holdout | count_n2 | 5.996 | 52.875 | 654 |
| holdout | count_n3 | 5.932 | 7.458 | 654 |
| holdout | count_n5_strict | 5.478 | 5.042 | 654 |
| holdout | persistence_1s | 5.594 | 5.333 | 654 |
| holdout | persistence_2s | 5.686 | 5.125 | 654 |
| holdout | persistence_3s_strict | 6.012 | 5.708 | 654 |
| holdout | vote_60 | 7.624 | 11.875 | 654 |
| holdout | vote_80 | 7.448 | 10.375 | 654 |
| holdout | vote_90_strict | 7.588 | 8.042 | 654 |

Timing varies with host load; attendance metrics and data/configuration hashes should reproduce exactly.

## Week 6 decision

Carry the selected configuration into quantitative testing with approved real SG-4 output and independently
labelled student-session truth. Check confidence semantics, recognition freshness, camera coverage and
the team's attendance policy before deployment. Tune on a development partition and retain separate real validation data.

## Reproduction

```text
python -m sg5_attendance evaluate
```

Dataset manifest SHA-256: `5c774aa17bca6df4fe6a0b16eda959b69dc05ca9ffcd1a5469e4a94aae708c6c`.
See metrics.json for all counts/configurations/case errors and metrics.csv for a spreadsheet-friendly table.
