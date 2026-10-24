# Lab 6 — Quantitative Comparison (SG-1)
Deliverable: the candidate detectors compared on the **same real data** with the **same
metrics**, and a decision that follows from the evidence rather than from taste.

Everything before this lab was measured on cartoon mock frames. This is the first SG-1 result
that says anything about a real classroom.

## 1. What changed since Lab 5

| | Lab 5 | Lab 6 |
|---|---|---|
| Data | 30 cartoon mock frames, 112 synthetic "faces" | **3 labelled frames from our own lecture recording**, 83 hand-checked faces |
| Candidates | Haar, YuNet | Haar, YuNet, **SCRFD-10GF** (the "stronger small-face model" Lab 2 promised to test) |
| Variables | score threshold, `min_face` | score threshold **and input resolution** |
| Scoring | precision/recall/AP@0.5, size bins | same, plus **ignore regions** so ambiguous heads cannot swing the result |

New code: `detector.py` gained a `scrfd` mode (SCRFD-10GF through onnxruntime, ~40 lines of
anchor decoding instead of the whole `insightface` package, which is painful on a Jetson) and
a `resize` option; `eval_sg1.py` gained ignore-region scoring; `compare_sg1.py` runs the whole
grid in one command.

## 2. The test set
`datasets/raw/cr29_2026-10-06`, built with the tools in `datasets/tools/` — see
`datasets/README.md` for the full procedure and the annotation protocol.

* 12 frames sampled across the 70-minute lecture; **3 labelled so far** (frames 1, 3, 5).
* **83 scored faces** (27.7 per frame) + 4 ignore regions.
* Size distribution: **small <40 px: 50, medium 40-80: 33, large >80: 0.**
  Every face in this room is 23-65 px wide. The "large face" column is empty by construction.

**Honesty note, and it matters for how you read the recall column.** The ground truth was
*seeded* by an ensemble of detectors (SCRFD, YuNet, each also tiled, all at low thresholds)
and then corrected by hand: 16 candidates were rejected as chairs/arms/duplicates, 4 marked
ignore, and **0 missed faces were found** in the quadrant sweep. A face that no detector
proposed and that the reviewer did not notice is therefore absent from the ground truth, so
**every recall figure here is an upper bound**, and the comparison is biased in favour of the
models that seeded it. The ranking below is still informative because the *gaps* are large and
the mechanism behind them is independently checkable (section 4) — but a from-scratch hand
labelling is required before any of this is a final claim. See `datasets/README.md`.

Reproduce:
```bash
python module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt     datasets/raw/cr29_2026-10-06/gt.json --tag cr29
```
Full table: [`evaluation/sg1_cr29_lab6.md`](../../../evaluation/sg1_cr29_lab6.md); every run is
appended to `evaluation/sg1_results.json`.

## 3. Results

### 3a. The three architectures, at their best threshold
| Config | P | R | F1 | R small<40 | FP/frame | landmarks | ms/frame (PC) |
|---|---|---|---|---|---|---|---|
| Haar (Week 4 baseline) | 0.900 | **0.108** | 0.194 | 0.120 | 0.33 | 0.000 | 271 |
| **YuNet @0.5, native** | 0.964 | **0.976** | **0.970** | **1.000** | 1.00 | 1.000 | **72** |
| SCRFD-10GF @0.5, native | 0.913 | 0.759 | 0.829 | 0.720 | 2.00 | 1.000 | 145 |

Haar finds **1 face in 10** and is the slowest thing in the table — on a 2560x1440 frame its
sliding window costs 271 ms to achieve almost nothing. It is finished as a candidate; it stays
in the code only as the "what a 2001 method does" reference for the report.

### 3b. Score threshold
| Threshold | YuNet P / R | SCRFD P / R |
|---|---|---|
| 0.3 | 0.853 / 0.976 | 0.807 / 0.855 |
| 0.5 | **0.964 / 0.976** | 0.913 / 0.759 |
| 0.6 | 0.988 / 0.952 | 0.925 / 0.590 |
| 0.8 | 1.000 / 0.831 | 1.000 / 0.120 |

YuNet has a genuinely flat operating region: between 0.3 and 0.5 recall does not move at all
(0.976) while false positives fall from 4.67 to 1.00 per frame. **0.5 is free precision.**
Above 0.6 it starts losing real faces. SCRFD degrades much faster — by 0.8 it has lost 88% of
its recall.

This revises the Week 5 recommendation (`score=0.3`, chosen on mock data): on real data 0.5 is
strictly better, same recall and a quarter of the false positives.

### 3c. Input resolution — the result that explains everything else
| Config | R | R small<40 | ms/frame |
|---|---|---|---|
| YuNet @0.5, 960 px | 0.060 | 0.000 | 17 |
| YuNet @0.5, 1280 px | 0.289 | 0.020 | 18 |
| YuNet @0.5, 1920 px | 0.843 | 0.760 | 47 |
| **YuNet @0.5, native 2560 px** | **0.976** | **1.000** | 72 |
| SCRFD @0.5, 960 px | 0.795 | 0.760 | 183 |
| SCRFD @0.5, 1280 px | 0.807 | 0.780 | 151 |
| SCRFD @0.5, native 2560 px | 0.759 | 0.720 | 145 |

YuNet's accuracy is **almost entirely a function of input resolution**: 0.060 → 0.976 recall
from 960 px to native, for 4x the time. SCRFD, by contrast, barely reacts to the input size at
all (0.795 → 0.759) — because SCRFD-10GF letterboxes whatever you give it into a **fixed
640x640 network input**. Feeding it a 2560-px frame and feeding it a 960-px frame produce
almost the same tensor; a 30-px face arrives as a 7-px face either way.

That is the mechanism, and it is the real finding of this lab: in this classroom, **effective
pixels-on-face dominates model architecture**. The "stronger" model loses because it throws
the pixels away before it looks.

## 4. Error analysis
* **Haar:** 0.108 recall, and its misses are not random — it needs a roughly frontal, upright,
  evenly lit face. In an overhead CCTV view almost nobody qualifies.
* **SCRFD at native resolution:** every miss is a small face (small-bin recall 0.720 vs
  medium-bin 0.818) and the cause is the 640x640 letterbox, confirmed by the fact that giving
  it *more* input pixels does not help, while cutting the frame into tiles does — see
  [Lab 7](../lab7_robustness/README.md), where the identical model jumps to 0.940 recall.
* **YuNet's 2 remaining misses (2.4%)** are the hardest heads in the room: faces turned so far
  that the annotation protocol nearly marked them `ignore`.
* **False positives:** at 0.5, YuNet averages 1.0 per frame. SG-2's quality gate is supposed to
  absorb exactly these; Lab 8 confirms it does.
* **Ignore regions earned their keep:** 4 ambiguous heads across 3 frames. With 83 faces, a
  single arbitrary call on one of them is worth ~1.2% of recall — larger than the gap between
  YuNet @0.5 and @0.3.

## 5. Decision
**SG-1 ships YuNet, `score_threshold=0.5`, at native camera resolution.**

| Criterion | Why YuNet wins |
|---|---|
| Recall (the metric that matters: a missed face can never be marked present) | 0.976 vs 0.759 (SCRFD) and 0.108 (Haar) |
| Small faces — the whole back-row problem | 1.000 vs 0.720 and 0.120 |
| Speed | 72 ms vs 145 ms and 271 ms — **it is also the fastest** |
| Landmarks for SG-2 | yes (Haar: none) |
| Jetson suitability | ~75k parameters, 232 KB ONNX |

It is rare and slightly suspicious for one option to win every column, which is why section 3c
matters: the reason is understood, not lucky.

**Backup candidate (required by the midterm rubric): SCRFD-10GF tiled 2x2**, which reaches the
same F1 (0.969) by a different route — see Lab 7. It costs 10x the time, so it is the fallback
if the Jetson turns out to need a smaller input than the full frame, where YuNet collapses
(0.289 recall at 1280 px) but tiled SCRFD does not.

## 6. What is NOT settled
* **3 labelled frames, 83 faces.** A single hard frame moves recall by ~1%. The 9 remaining
  extracted frames must be labelled before Lab 13.
* **One room, one camera, one lecture, one time of day.** Nothing here transfers to a different
  room without re-measuring.
* **Ground truth is detector-seeded** (section 2). The YuNet-vs-SCRFD *gap* is large enough to
  survive that, but the absolute recall figures are optimistic.
* **No WIDER FACE run.** The public benchmark would give a bias-free comparison of the same
  three models; it is the obvious next experiment and needs no new annotation work.
* **Timings are a MacBook CPU.** Jetson numbers are Lab 9-10 with SG-6; `--suite jetson` runs
  the shortlist worth profiling.
