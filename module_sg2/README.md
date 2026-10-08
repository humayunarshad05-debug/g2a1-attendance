# SG2 — Face Quality, Alignment & Preprocessing

**Project:** Automatic Class Attendance (G2-A1) · CS-477 SEECS CV Face-Off 2026
**Members:** Muhammad Ibraheem (414115), 

## Purpose
SG1 gives us boxes around faces. Before SG3 tries to recognise *who* it is, SG2:
1. **Checks quality** — rejects faces that are too small, blurry, dark, washed-out, flat or turned sideways, and says *why*.
2. **Aligns** — finds the eyes/nose/mouth and **rotates + scales the face at run time** so the eyes are always level and in the same place (works for any tilt; tested up to ±45°).
3. **Normalizes** — outputs a fixed 112×112 BGR face with CLAHE lighting correction.

This separates "bad image" failures from "wrong identity" failures, so SG3's accuracy can be measured fairly.

```
Camera -> SG1 detection -> [SG2: quality check -> landmarks -> rotate/align -> normalize -> accept/reject] -> SG3 recognition
```

## Files
| File | What it is |
|---|---|
| `sg2_quality_align.py` | **The module.** `FaceQualityAligner.process(frame, detection)` |
| `configs/*.json` | All settings/thresholds. `selected.json` = current chosen configuration |
| `interface/` | V1 interface spec + example input/output JSON |
| `mock_sg1.py` | Stand-in for SG1 so we can work without waiting for them |
| `demo.py` | Visual demo on image / video / webcam, incl. live rotation |
| `run_experiment.py` | Week 5 controlled experiment (A–E configurations, metrics, threshold sweep) |
| `test_sg2_interface.py` | Automatic check that the output obeys the V1 interface |
| `download_models.py`, `get_test_faces.py` | Reproducible setup (models/data are NOT committed) |
| `results/` | Experiment outputs (tables + example sheet) |

## Dependencies & setup
Python 3.8+, OpenCV ≥ 4.5.4 (for `cv2.FaceDetectorYN`), NumPy. Runs on CPU; no GPU or training needed.
```bash
pip install -r requirements.txt
python download_models.py          # YuNet face/landmark model, ~300 KB -> models/
python get_test_faces.py --samples # quick public sample photos -> test_data/
# better: pip install scikit-learn && python get_test_faces.py --lfw 300
```

## How to run
```bash
python test_sg2_interface.py                                 # interface check (no model needed)
python demo.py --image test_data/sample_t1.jpg --rotate 30   # rotate input 30° -> faces come out upright
python demo.py --camera 0                                    # live: r/l rotate ±15°, b blur, q quit
python run_experiment.py --images test_data                  # Week 5 experiment -> results/
```
Use in code (what SG6 calls in the integrated pipeline):
```python
from sg2_quality_align import FaceQualityAligner
sg2 = FaceQualityAligner("module_sg2/configs/selected.json")
for r in sg2.process_frame(frame, sg1_detections, frame_id=i):
    if r["accepted"]:
        sg3.recognize(r["normalized_face"])
```

## Interface (V1) — summary
**In:** BGR frame + SG1 detection `{"face_id", "bbox": [x,y,w,h] px, "confidence": 0–1, "landmarks": optional 5×[x,y]}`
**Out:** `{"accepted", "reject_reasons", "quality", "alignment", "normalized_face": 112×112×3 uint8 or None, ...}`
Full spec: [`interface/SG2_V1_INTERFACE.md`](interface/SG2_V1_INTERFACE.md)

## Week 5 experiment
**Question:** which landmark/alignment method gives the straightest, most consistent faces for SG3, and which thresholds separate good from bad faces?

**Method:** clear frontal faces are damaged on purpose in known ways (rotation ±15/30/45°, mild blur/dark = should ACCEPT; strong blur, tiny, dark, overexposed, low contrast = should REJECT). Every configuration sees the same images and the same thresholds.

| Config | Landmarks from | Alignment |
|---|---|---|
| A (Week 4 baseline) | none | plain crop, no rotation |
| B | Haar eye detector inside the box | 2-point (eyes) rotation |
| C | YuNet run inside the box by SG2 | 5-point similarity |
| D | SG1's own 5 landmarks | 5-point similarity |
| E (proposed) | SG1 landmarks + **2-pass upright refinement** | 5-point similarity |

Metrics: good-accept %, bad-reject %, residual roll after alignment (°), landmark error NME (%), consistency (NCC between aligned rotated face and aligned clean face), landmark-found %, ms per face.

**Current results (preliminary run, 14 source faces × 14 variants = 196 test faces per config, laptop CPU):**

| Config | good acc. % | bad rej. % | roll err (rotated) ° | NME % | consistency | landmarks found % | ms/face |
|---|---|---|---|---|---|---|---|
| A baseline | 100 | 100 | 20.7 | 38.8 | 0.44 | 0 | 0.5 |
| B Haar eyes | 100 | 100 | 15.9 | 31.3 | 0.43 | 37 | 8.0 |
| C YuNet in ROI | 99.1 | 100 | 8.2 | 14.8 | 0.57 | 99 | 11.7 |
| D SG1 landmarks | 99.1 | 100 | 7.8 | 14.3 | 0.57 | 99 | 1.3 |
| **E SG1 + refine** | 99.1 | 100 | **4.0** | **10.9** | **0.81** | 99 | 1.7 |

Blur threshold sweep: `min_blur` 40–60 rejects 100% of strong blur while keeping 99% of good faces; above 80 good faces start getting rejected (120 → 91%). Selected: 60.

**Decision for Week 6:** use **E** (`configs/selected.json`). Haar eyes fail on most faces (found only 37%) so B barely helps. Landmarks re-detected on tilted faces are inaccurate; straightening first and re-detecting halves the remaining tilt for +0.4 ms. Re-run on LFW + our own classroom photos for the Week 6 comparison.

## Current limitations
* Test set is small and made from online photos; quality thresholds still need tuning on **real classroom frames** (far, small, side-lit faces).
* Yaw (side-turn) check only works when 5 landmarks exist; there is no up/down (pitch) check yet.
* "Good/bad" labels are synthetic; effect on SG3's recognition accuracy (with vs without alignment) must be measured together with SG3 in Week 6.
* Speed: ~1–2 ms/face normally, but ~15–20 ms/face when a face is strongly tilted (the refinement re-runs YuNet up to 2×). Set `refine_passes: 1` if this is too slow on Jetson.
* Not yet profiled on the Jetson Orin Nano (CPU-only OpenCV, so it should be light; SG6 to confirm).
