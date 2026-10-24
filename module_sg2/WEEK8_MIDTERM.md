# SG-2 — Week 8 Midterm (Stage 1) Report & Demo Script
**Module:** Face Quality, Alignment & Preprocessing · **Members:** Muhammad Ibraheem (414115), Haleema Kausar
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

---

## 1. One-paragraph summary
SG-2 decides which detected faces are worth recognising and straightens the ones that
are. The Week 5 experiment compared five landmark/alignment strategies and chose
**config E** (SG-1's landmarks plus a second upright refinement pass); re-run this week
on **154 variants of 11 real student faces** instead of borrowed internet photos, E still
wins every alignment metric: residual tilt **18.35° → 1.76°**, landmark error
**38.5% → 6.5% NME**, consistency **0.259 → 0.816**, for **0.55 ms per face**. The
module's thresholds, however, were tuned on portraits, and measuring them on our own
lecture recording shows they **accept 2.5% of real classroom faces**. That number, not
the alignment quality, is SG-2's finding for the midterm, and it is a decision the team
has to take together rather than a bug SG-2 can fix alone.

## 2. Status against the 14-lab roadmap
| Lab | Deliverable | Status |
|---|---|---|
| 1-3 | Problem, candidates, frozen interface + gate test | Done |
| 4 | Baseline (crop + resize, config A) | Done |
| 5 | Five-config alignment comparison, blur sweep | Done (Week 5, on borrowed photos) |
| 6 | **Quantitative comparison on our own faces** | **Done** |
| 7 | **Threshold study on real classroom faces** | **Done** |
| 8 | **Integration Gate 1** | **Done** |
| 9-10 | Jetson deployment & profiling | Blocked on SG-6 |
| 11-14 | Integration Gate 2 → Face-Off | Not started |

## 3. Evidence for rubric component A (15 marks)

### A1. Working prototype (7)
```bash
python module_sg2/test_sg2_interface.py                      # interface gate, no model needed
python module_sg2/download_models.py                         # 230 KB YuNet
python module_sg2/get_test_faces.py --enrollment             # build the test set from OUR photos
python module_sg2/run_experiment.py --images test_data       # the five-config comparison
python module_sg2/sweep_classroom.py --video "Class Dataset/CR # 29 ... .mp4"
python module_sg2/demo.py --image <any photo> --rotate 30    # visual: tilted in, upright out
```

### A2. Primary selection and backup, with evidence (4)
| | Primary | Backup |
|---|---|---|
| Config | **E** - SG-1's 5 landmarks + 2-pass upright refinement | **D** - SG-1's landmarks, single pass |
| Residual tilt after alignment | **1.76°** | 5.76° |
| Landmark error (NME) | **6.5%** | 11.7% |
| Consistency (same face, rotated vs clean) | **0.816** | 0.562 |
| ms/face | 0.55 | 0.47 |
| Why the backup | - | if the Jetson cannot afford the second YuNet pass on a tilted face, D costs 0.08 ms less and loses 4° of accuracy |

Rejected: **A** (crop only - 18.35° residual tilt, no landmarks, the Week 4 baseline);
**B** (Haar eye detector - works, but finds eyes on only 93% of faces and is 7x slower
than D); **C** (re-running YuNet inside the box - same accuracy as D for 16x the time,
because SG-1 already produced those landmarks).

### A3. V1 contract and reproducibility (2)
`interface/SG2_V1_INTERFACE.md`, enforced by `test_sg2_interface.py` against
`interface/example_input.json`. Every threshold is in `configs/*.json`, not in the code.

### A4. Preliminary results and limitations (2)
Section 5 below, and each lab write-up in `weekly_work/`.

## 4. Demo script (6 minutes)

| Time | Do | Say |
|---|---|---|
| 0:00 | `python module_sg2/demo.py --image <photo> --rotate 30` | "Input tilted 30°, output upright and 112×112. That rotation is computed per face at run time, not baked in." |
| 1:00 | `python module_sg2/test_sg2_interface.py` | "Interface gate: every output key, 112×112 uint8 when accepted, `None` plus reasons when rejected, no crash on a broken box." |
| 2:00 | Open `results/` from `run_experiment.py` | "Five configurations, same 154 real face variants. E takes residual tilt from 18° to 1.8° and doubles consistency, for half a millisecond." |
| 3:30 | Open `evaluation/sg2_cr29_thresholds.md` | "Now the uncomfortable number. On real classroom faces our Week 5 defaults accept 2.5%. Not because alignment is bad - because every face here is 22-81 px and nobody looks at the camera." |
| 5:00 | Point at the yaw column | "Relaxing size alone caps at 32%. Yaw is the binding constraint, and that is a camera-placement question for SG-6, not a threshold we can tune away." |
| 5:30 | Honesty slide | "Accept rate is not accuracy. Whether a 24-px face recognises correctly is SG-3's measurement, and we have to agree the line together." |

### Be ready to explain (both members)
* **What alignment is for.** The recogniser was trained on faces whose eyes sit in fixed
  positions. Feed it a tilted face and you are asking it to spend capacity on geometry
  instead of identity.
* **Why two passes (config E).** Landmarks detected on a tilted face are themselves
  tilted and inaccurate; straighten first, re-detect upright, and the remaining tilt
  halves. Costs 0.08 ms.
* **What NME is.** Landmark error as a percentage of eye-to-eye distance, so it is
  comparable across face sizes.
* **What consistency measures.** Align the same face clean and rotated; correlate the two
  results. 1.0 means rotation made no difference, which is the whole point.
* **Why yaw is a rejection and not something you fix.** A 2-D rotation cannot turn a head
  that is pointing away. Rotating it would invent pixels.
* **Why accept rate is not accuracy.** A rejected face is a missed chance to recognise; an
  accepted bad face is a chance to recognise *wrongly*. The cost of each is SG-3's and
  SG-5's to measure.

## 5. Known limitations — say these first
1. **Thresholds are not settled.** Defaults accept 2.5% of real faces; the relaxed
   proposal accepts 43-64%. Neither is justified until SG-3 measures what recognition
   does with those extra faces.
2. **The alignment comparison uses 11 source faces** (the only enrollment photos frontal
   enough to be trusted as clean "good" sources), expanded to 154 by controlled damage.
   Small, and synthetic damage is not real motion blur.
3. **Good/bad labels are synthetic.** We damaged the images, so we know the answer. Real
   classroom faces have no such labels.
4. **No pitch check.** Yaw (left-right) is checked; up-down head tilt is not.
5. **Speed is 0.5-2 ms/face normally but 15-20 ms when a face is strongly tilted** (the
   refinement re-runs YuNet). On the Jetson that may need `refine_passes: 1`.
6. **Not profiled on the Jetson.** CPU-only OpenCV, so it should be light, but SG-6 has
   not confirmed.

## 6. What SG-2 needs from the rest of the team
| From | What | Why it blocks us |
|---|---|---|
| **SG-3** | Recognition accuracy as a function of face size and yaw | Without it there is no principled place to put the threshold; we are trading unknowns |
| **SG-1 + SG-3** | A decision on integration issue 6 (`bbox`/`box`, `reject_reasons`/`reject_reason`) | The pipeline runs through an adapter; that should be temporary |
| **SG-6** | Camera placement | Yaw is the binding constraint, and no threshold fixes a camera pointed at the tops of heads |
| **SG-6** | Jetson timings for `refine_passes` 1 vs 2 | Decides whether config E or D ships |

## 7. Files
| Path | What |
|---|---|
| `sg2_quality_align.py` | the module - `FaceQualityAligner.process(frame, detection)` |
| `configs/*.json` | the five experiment configurations + `selected.json` |
| `interface/SG2_V1_INTERFACE.md`, `interface/example_input.json` | the contract and its test fixture |
| `run_experiment.py` | the five-config comparison |
| `sweep_classroom.py` | threshold study on real classroom faces |
| `mock_sg1.py` | stand-in for SG-1, so SG-2 can work alone |
| `get_test_faces.py`, `download_models.py` | reproducible setup |
| `weekly_work/lab{6,7,8}_*/` | per-lab write-ups |
| `evaluation/sg2_cr29_thresholds.md`, `evaluation/sg2_results.json` | logged results |
