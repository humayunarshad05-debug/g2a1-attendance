# SG-1 Week 5 — Experimental Results & GitHub Readiness
**Members:** Abbas Rahman (453811), Hamayun Arshad (454460)
**Task (per CS477 Week 5 Sub-group Tasking doc):** Compare the Week 4 detector (Haar) against at
least one alternative/configuration. Vary a meaningful parameter (confidence threshold / input
resolution / NMS threshold). Include small/distant, pose-varied and partially occluded faces.

## 1. Configurations compared
Baseline (Week 4) = Haar cascade. Alternative (Week 5) = YuNet, swept across its confidence
**score threshold** (the main tunable parameter) and, secondarily, **min_face** (the minimum
detectable box size, the closest proxy this codebase has to a resolution/scale parameter).

All runs used the **same Week 3 test data and metrics**: `interfaces/mock/frames/*.png` (30
frames, 112 ground-truth faces) + `interfaces/mock/ground_truth.json`, scored with
`module_sg1/eval_sg1.py` (precision/recall/F1/AP@0.5 at IoU&ge;0.5, recall by face-size bin,
ms/frame). Every run below is logged in `evaluation/sg1_results.json` (tag `week5_mock`).

**Run command (reproducible by any peer):**
```bash
python module_sg1/eval_sg1.py --mode yunet --score <0.3|0.5|0.6|0.7|0.9> --tag week5_mock
python module_sg1/eval_sg1.py --mode yunet --score 0.3 --min_face 10 --tag week5_mock
python module_sg1/eval_sg1.py --mode haar --tag week5_mock
```

## 2. Comparison table (mock test set, Week 3 data/metrics)

| Config | Precision | Recall | F1 | AP@0.5 | Recall (large>80px) | Recall (small<40px) | ms/frame |
|---|---|---|---|---|---|---|---|
| Haar (Week 4 baseline) | 1.00 | 0.161 | 0.277 | 0.161 | 0.22 | 0.00 | 8.04 |
| YuNet, score=0.3 | 1.00 | **0.732** | **0.845** | 0.732 | **1.00** | 0.00 | 6.57 |
| YuNet, score=0.5 | 1.00 | 0.705 | 0.827 | 0.705 | 0.963 | 0.00 | 6.57 |
| YuNet, score=0.6 (prior default) | 1.00 | 0.679 | 0.809 | 0.679 | 0.927 | 0.00 | 6.61 |
| YuNet, score=0.7 | 1.00 | 0.643 | 0.783 | 0.643 | 0.878 | 0.00 | 6.58 |
| YuNet, score=0.9 | 0.00 | 0.000 | 0.000 | 0.000 | 0.00 | 0.00 | 6.47 |
| YuNet, score=0.3, min_face=10 | 1.00 | 0.732 | 0.845 | 0.732 | 1.00 | 0.00 | 6.50 |

## 3. False / missed detection analysis
- **Precision never drops below 1.00** for any working configuration &mdash; YuNet produces **zero
  false positives** on the mock set at every threshold from 0.3 to 0.7. Only at score=0.9 does it
  collapse to zero detections entirely (threshold too strict for the mock faces' actual
  confidence range) &mdash; a clear example of a **missed-detection failure mode caused purely by
  over-tuning the threshold**, not a model limitation.
- **min_face has zero measurable effect** (10 vs 20 vs 40, all identical results): YuNet simply
  never proposes a box over the tiny BACKROW face at all, at any min_face setting. This is a
  useful negative result &mdash; it shows the small-face miss is a **detector/input-resolution
  limitation**, not a post-filter threshold we can tune away. Confirms the Lab 6/7 plan to test
  real multi-scale input or a stronger small-face detector (SCRFD/RetinaFace) rather than further
  threshold tuning.
- **Recall on small faces (<40px) is 0.00 for every configuration, including Haar.** This is the
  single biggest limitation found this week and the clearest justification for the Week 6
  controlled comparison against SCRFD/RetinaFace.

## 4. Real-world qualitative check (not cartoon mock data)
The mock set has no pose variation or occlusion, so to directly address the task's "small/distant,
pose-varied and partially occluded faces" requirement, both detectors were also run on a real
group photo (`module_sg1/detection.png`, 640x427) containing faces at multiple scales, angles, and
partial occlusion (two people in the background, one running, both partly hidden behind trees).

| Mode | Faces found | Landmarks | ms (this real photo) |
|---|---|---|---|
| Haar | 4 / 8 visible people | 0 | 67.6 |
| YuNet, score=0.3 | **6 / 8 visible people** | 6 | **10.2** |

See `haar_real_test.png` and `yunet_real_test.png` in this folder. YuNet found 2 more real faces
than Haar (including one Haar missed entirely), ran **~6.6x faster** on this real image, and
produced usable landmarks on every detection. **Both detectors missed the same 2 people** &mdash;
the ones furthest away and most occluded by trees &mdash; which matches the small-face recall gap
already seen quantitatively on the mock set, and is the concrete real-world failure case for this
module going into Week 6.

Caveat: this is one real photo, not a labelled classroom dataset, so it is qualitative evidence
only (no precision/recall can be computed without ground-truth boxes). Collecting/annotating real
classroom frames is still outstanding (see `module_sg1/README.md` dataset plan) and is the next
real-data step, independent of this week's parameter study.

## 5. Recommended Week 6 configuration
**YuNet, score_threshold = 0.3.** Evidence: best recall (0.732) and F1 (0.845) of every
configuration tested, precision stays perfect (1.00), it is the fastest option on both the mock
set and the real photo, and it is the only option that provides landmarks (required by SG-2).
`min_face` has no measurable effect at this threshold, so it is left at its default (20px) rather
than introducing an unjustified parameter change.

This becomes the candidate carried into Lab/Week 6's rigorous quantitative comparison against
SCRFD/RetinaFace, where the goal is specifically to close the small-face recall gap this
experiment confirmed.

## 6. GitHub readiness evidence
- **Versioned detector/config:** `module_sg1/detector.py` (haar + yunet modes, with
  `score_threshold`/`min_face` as constructor parameters) is committed in the module's own folder.
- **Runnable inference command:** `python module_sg1/eval_sg1.py --mode yunet --score 0.3` (see
  §1) reproduces every number in this report from a clean clone, using only files already in the
  repo (`interfaces/mock/`, `module_sg1/models/face_detection_yunet_2023mar.onnx` per the download
  instructions in `module_sg1/README.md`).
- **Sample input/output:** `module_sg1/detection.png` (input) and `haar_real_test.png` /
  `yunet_real_test.png` (annotated outputs) in this folder; `evaluation/sg1_results.json` holds
  every run's full metrics (tag `week5_mock`).
- **Interface preserved for SG-2/SG-4:** no change to the frozen `face_id`/`box`/`confidence`/
  `landmarks` output shape in `interfaces/INTERFACES.md` &mdash; only internal detector parameters
  changed, confirmed by `module_sg1/test_sg1.py` still passing.
