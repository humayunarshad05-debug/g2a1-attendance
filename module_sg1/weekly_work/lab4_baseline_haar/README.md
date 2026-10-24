# Lab 4 — Baseline Prototype (SG-1)
Deliverable: first working algorithm against standardized (mock) input +
a reproducible baseline result.

## What was built
- `detector.py` (snapshot in this folder): `FaceDetector` class, `"haar"` mode —
  OpenCV's built-in Haar cascade (`haarcascade_frontalface_default.xml`),
  `detectMultiScale3` with `outputRejectLevels=True` so a confidence-like score
  is available. The raw reject-level score is **squashed with a sigmoid** into
  `0..1` to satisfy the interface — it is explicitly **not a calibrated
  probability**, just a monotonic ranking score.
- No landmarks from Haar (`landmarks: None` for every box) — SG-2 falls back to
  crop+resize alignment for these faces.
- `eval_sg1.py` (snapshot in this folder): the evaluation harness — precision,
  recall, F1, AP@0.5 (VOC-style interpolated), recall broken down by face-size
  bin (small/medium/large), false positives/frame, landmark availability rate,
  ms/frame. Every run appends a row to `evaluation/sg1_results.json`.

## First logged result (mock cartoon data — pipeline check, NOT accuracy evidence)
```
python module_sg1/eval_sg1.py --mode haar
```
| Metric | Value |
|---|---|
| Precision | 1.00 |
| Recall | 0.161 |
| F1 | 0.277 |
| AP@0.5 | 0.161 |
| Recall (small faces, <40px) | 0.00 |
| Recall (large faces, >80px) | 0.22 |
| ms/frame | 8.36 |

As expected for a baseline on cartoon faces: Haar finds almost nothing small,
and even on large cartoon faces its recall is weak — this is exactly why Haar
is the **baseline to beat**, not the final choice.

## Why this matters for the pipeline
This is the **first real (non-mock) module code** run end-to-end through
`run_all_gate_tests.py` → `integration/run_pipeline.py --video ...`, satisfying
the guide's Lab 4 requirement of "first working algorithm against standardized
input; reproducible baseline result."
