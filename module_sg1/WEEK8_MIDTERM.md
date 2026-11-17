# SG-1 — Week 8 Midterm (Stage 1) Report & Demo Script
**Module:** Classroom Face Detection · **Members:** Abbas Rahman (453811), Hamayun Arshad (454460)
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

> **Superseded on 27 Oct 2026.** This document records the state at the Week 8
> midterm, when the Jetson had not been booted. It has since been booted and
> measured: see `documentation/G2A1_Jetson_Readings.pdf`. Rubric component C is
> now met; the remaining Jetson blocker is that there is no GPU path (no CUDA
> toolkit), so all readings are CPU-only. The rest of this document stands.


---

## 1. One-paragraph summary
SG-1 takes a camera frame and returns a box, a confidence and 5 landmarks for every face.
The Week 4 baseline (Haar) finds **1 face in 10** on our own classroom recording. Comparing
three detector families on 83 hand-checked faces from that recording, SG-1 now ships **YuNet at
score threshold 0.5 and native camera resolution: precision 0.964, recall 0.976, F1 0.970,
small-face recall 1.000, 72 ms/frame** — the most accurate *and* the fastest option tested. The
deciding factor turned out not to be the model but the **number of pixels that reach it**, which
also explains why the heavier SCRFD-10GF loses (it letterboxes everything into 640x640) and why
tiled inference rescues it. Real SG-1 output now drives the whole pipeline end-to-end on real
video (Integration Gate 1), where it exposed the system's current bottleneck: **SG-2's quality
gate rejects 97% of the faces SG-1 finds.**

## 2. Status against the 14-lab roadmap
| Lab | Deliverable | Status |
|---|---|---|
| 1 | Problem & system definition | ✅ Done |
| 2 | Research & candidate algorithms | ✅ Done |
| 3 | Interface & experiment design (Phase-I gate) | ✅ Done |
| 4 | Baseline prototype (Haar) | ✅ Done |
| 5 | Alternative / parameter experiments (YuNet) | ✅ Done |
| 6 | **Quantitative comparison on real data** | ✅ Done |
| 7 | **Improved module & robustness** | ✅ Done |
| 8 | **Integration Gate 1** | ✅ Done |
| 9-10 | Jetson deployment & profiling | ❌ Blocked on SG-6 (no Jetson measurements exist yet) |
| 11-14 | Integration Gate 2 → Face-Off | ❌ Not started |

## 3. Evidence for Stage 1 rubric component **A** (15 marks)

### A1. Working prototype on representative input (7)
Three commands, all reproducible from a clean clone (plus the model download in
`module_sg1/README.md`):

```bash
# a) interface gate test - proves the frozen V1 contract still holds
python module_sg1/test_sg1.py

# b) measured accuracy on our own classroom data
python module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt     datasets/raw/cr29_2026-10-06/gt.json --tag cr29

# c) the whole system, real detector, real video
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --detector yunet --score 0.5 --start 200 --every 7000 --max_frames 12
```
Visual output for the demo: `python module_sg1/make_demo_images.py --frame
datasets/raw/cr29_2026-10-06/frames/frame_0003.png --gt datasets/raw/cr29_2026-10-06/gt.json
--frame_id 3` → a stacked Haar / YuNet / SCRFD comparison on one real frame.

### A2. Primary selection and backup, with comparative evidence (4)
| | Primary | Backup |
|---|---|---|
| Method | YuNet (OpenCV `FaceDetectorYN`), score 0.5, native res | SCRFD-10GF tiled 2x2 (onnxruntime) |
| F1 on our data | **0.970** | 0.969 |
| Recall / small-face recall | 0.976 / 1.000 | 0.940 / 0.920 |
| ms/frame (laptop CPU) | **72** | 743 |
| Why it is the backup | — | **resolution-independent**: if the Jetson cannot afford full-resolution frames, YuNet collapses (0.289 recall at 1280 px) and this does not (0.940 at either) |

Rejected: **Haar** (recall 0.108, and the slowest at 271 ms — a 2001 method on a 2026 problem);
**SCRFD untiled** (0.759 recall, beaten by a model 1/70th its size).

### A3. V1 contract, reproducibility, module role (2)
Output shape is unchanged since Lab 3 and still passes `interfaces/validate.py`:
`{"frame_id", "timestamp", "faces":[{"face_id", "box":[x,y,w,h], "confidence", "landmarks"}]}`.
Every experiment appends to `evaluation/sg1_results.json` (32 logged runs); the two comparison
tables are generated files, not hand-typed.

### A4. Preliminary results and known limitations (2)
Covered in section 5 below, and in each lab's README.

## 4. Demo script (8 minutes)

| Time | Do | Say |
|---|---|---|
| 0:00 | Show `datasets/raw/cr29_2026-10-06/demo/frame_0003_compare.jpg` | "Same frame, three detectors. Grey = ground truth. Haar finds 1 of 27. YuNet finds 29, SCRFD 21." |
| 1:00 | `python module_sg1/test_sg1.py` | "Interface gate, unchanged since Lab 3 — downstream modules are safe." |
| 2:00 | Open `evaluation/sg1_cr29_lab6.md` | "83 hand-checked faces from our own lecture. YuNet @0.5: P 0.964, R 0.976, F1 0.970, and the fastest." |
| 3:30 | Point at the resolution rows | "The real finding: YuNet goes 0.060 → 0.976 recall purely from input resolution. SCRFD barely moves, because it letterboxes to 640x640 whatever you give it. Pixels-on-face beat architecture." |
| 5:00 | Open `evaluation/sg1_cr29_lab7.md` | "Tiling the frame doubles SCRFD's effective face size: 0.759 → 0.940 recall, zero false positives. It does nothing for YuNet, which already runs native — a negative result we keep, because it rules out tiling for the shipped config." |
| 6:00 | `python integration/run_pipeline.py --video ... --detector yunet --score 0.5 --start 200 --every 7000 --max_frames 12` | "Gate 1: real detection into SG-2, SG-3, SG-4, SG-5. No mock anywhere. 287 real faces, no interface violations." |
| 7:00 | Point at the reject histogram | "And the gate did its job: SG-2 rejects 97% of them — faces too small and too yawed for thresholds tuned on portrait photos. We measured a relaxed config that takes it to 38%. That is a decision for SG-2 and SG-3, not for us." |
| 7:40 | Honesty slide (section 5) | "3 labelled frames, one room, one camera, no Jetson numbers yet." |

**Have ready:** the model file downloaded (`module_sg1/models/`), `Class Dataset/` mounted,
the two generated tables open, and the demo image open. Rehearse the pipeline command once —
it seeks through a 1.7 GB file.

### Be ready to explain (both members)
* **Precision vs recall, and which matters here.** Recall — a face SG-1 misses can never be
  marked present. Precision costs us only SG-2's time, and SG-2 filters anyway.
* **What AP@0.5 adds over recall.** Recall is at one threshold; AP sweeps all of them, so it
  cannot be gamed by picking a convenient operating point.
* **What an ignore region is and why we have 4.** Ambiguous heads (back of a head, face bowed
  into shadow). A detection landing there counts as neither hit nor false alarm. With 83 faces,
  one arbitrary call is worth ~1.2% recall — more than the gap between two thresholds.
* **Why our ground truth is biased, and by how much.** It was seeded by detectors and corrected
  by hand, so recall figures are upper bounds; the YuNet-vs-SCRFD *gap* survives it because
  tiled SCRFD independently reaches 0.940 against the same labels.
* **Why YuNet beats a model 70x its size.** SCRFD-10GF's fixed 640x640 input; our faces are
  23-65 px in a 2560-px frame.
* **Why tiling works.** Same face, smaller frame → larger after letterboxing. 20% overlap so a
  face on a tile edge is not cut in half; NMS merges duplicates.
* **What happens when no face is found.** `"faces": []`. Never `None`, never a crash.

## 5. Known limitations — state these before anyone asks
1. **3 labelled frames, 83 faces.** 9 more frames are extracted and waiting. A single hard
   frame moves recall by ~1%.
2. **Detector-seeded ground truth** → recall figures are upper bounds (see
   `datasets/README.md`).
3. **One room, one camera, one lecture, daytime.** Nothing here transfers without re-measuring.
4. **No large faces exist in this data** (0 of 83 above 80 px), so that column of every table
   is empty by construction.
5. **No Jetson numbers.** All timings are a MacBook CPU. This is rubric component C and it is
   blocked on SG-6.
6. **No WIDER FACE run** — the bias-free public comparison, and the obvious next experiment.

## 6. What SG-1 needs from the rest of the team
| From | What | Why it blocks us |
|---|---|---|
| **SG-6** | A booted Jetson + the measurement harness | Labs 9-10 cannot start. SG-1 is 90% of pipeline compute, so SG-1 is what has to fit |
| **SG-6** | Camera placement decision | 166 of 287 faces fail SG-2's yaw check because the camera looks at the tops of heads |
| **SG-2** | A decision on the thresholds in `lab8_integration_gate/sg2_relaxed.json` | At today's values the system can mark at most 3% of visible students present |
| **SG-3 / team** | `roster.csv` filled in (ID + consent per photo) | 52 enrollment photos are converted and checked, but without identities no real attendance number can exist |
| **SG-4** | Tracker on real data | Detection recall *per track* is the metric that matters at system level; per-frame recall overstates the problem |

## 7. Files
| Path | What |
|---|---|
| `module_sg1/detector.py` | the module — `mock`/`haar`/`yunet`/`scrfd` modes, `resize`, `tiles` |
| `module_sg1/eval_sg1.py` | metrics, ignore-region scoring, per-run logging |
| `module_sg1/compare_sg1.py` | runs a whole suite and generates the comparison table |
| `module_sg1/make_demo_images.py` | annotated before/after images for the demo |
| `module_sg1/test_sg1.py` | Lab 3 interface gate test |
| `module_sg1/weekly_work/lab{1..8}_*/` | per-lab deliverables and write-ups |
| `evaluation/sg1_cr29_lab6.md`, `_lab7.md` | generated result tables |
| `evaluation/sg1_results.json` | 32 logged runs, mock and real |
| `datasets/tools/`, `datasets/README.md` | how the test set and enrollment set were built |
