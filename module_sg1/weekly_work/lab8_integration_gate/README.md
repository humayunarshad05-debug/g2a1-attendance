# Lab 8 — Integration Gate 1 (SG-1)
Deliverable: SG-1's **real** output drives the rest of the pipeline — no mock mode anywhere —
on data the system is actually meant to handle.

## 1. What the gate required
Until now `integration/run_pipeline.py` fed SG-2 from `interfaces/mock/sg1_output.json`
(pre-canned answers about cartoon faces). Gate 1 asks for the real thing: camera frame →
real detector → SG-2 → SG-3 → SG-4 → SG-5 → `attendance.json`, without crashing and without
breaking the frozen V1 contract.

## 2. What was done
`integration/run_pipeline.py` (SG-6's file; changes agreed as part of this gate) gained:

| Option | Why |
|---|---|
| `--detector {haar,yunet,scrfd} --score --resize --tiles` | the pipeline now runs **the detector SG-1 chose on evidence** in Lab 6, instead of being hard-wired to Haar |
| `--start SECONDS`, `--every N` | a 70-minute recording has ~105,000 frames and consecutive frames are near-duplicates. Seeking to sampled frames turns a 10-minute demo into a 3-second one |
| `--sg2_config` | lets SG-1 and SG-2 test threshold changes against real data without editing each other's code |
| SG-2 reject-reason histogram in the summary | the gate's actual diagnostic output (section 4) |

Run it:
```bash
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --detector yunet --score 0.5 --start 200 --every 7000 --max_frames 12
```

## 3. Result: the gate passes
12 frames sampled across the lecture, real YuNet detection, every stage running:

```
SG-1: yunet score=0.5 resize=native tiles=none
=== TIMING (average ms per frame) ===
  SG-1 detect       84.93 ms
  SG-2 quality       9.40 ms
  SG-3 recognize     0.28 ms
  SG-4 track         1.76 ms
  SG-5 decide        0.12 ms
  Overall: 12 frames in 3.35s = 3.6 FPS (this PC)
  Faces detected: 287, rejected by SG-2: 278 (97%), accepted: 9
```

* **287 real faces detected** (23.9 per frame — consistent with the 27.7 ground-truth faces per
  frame measured in Lab 6).
* **No interface violations.** `validate_sg1/2/3/4/5` run on every frame and none raised.
* **No crashes** over 12 frames of real 2560x1440 video, including frames where the room is
  half empty.
* SG-1 is **90% of the pipeline's compute** (84.93 of 96.5 ms). Whatever SG-6 optimises on the
  Jetson, it is this.

## 4. The real finding: SG-2 rejects 97% of what SG-1 finds
This is what an integration gate is for — neither module is broken on its own, and the
handoff between them is.

```
SG-2 reject reasons: extreme_pose_yaw=244, too_small=177, too_dark=13,
                     too_blurry=7, extreme_roll=2, low_contrast=1
```
(reasons are counted per face and a face can fail several checks at once)

**Cause.** SG-2's thresholds were tuned in Week 5 on 14 frontal portrait photographs
(`module_sg2/README.md`): `min_face_size=40`, `max_yaw_dev=0.22`. Our classroom is an
**overhead rear-corner CCTV camera**, where:
* every face is **23-65 px** wide — Lab 6 measured **zero** faces above 80 px, and 50 of 83 are
  below 40 px, i.e. **below SG-2's minimum size by construction**;
* nobody looks at the camera, so almost every face is yawed past 0.22.

**Quantified fix.** SG-1 proposed a relaxed configuration
([`sg2_relaxed.json`](sg2_relaxed.json)) with `min_face_size=22`, `max_yaw_dev=0.45`, and
re-ran the identical pipeline:

| SG-2 config | Accepted | Rejected | Dominant reason |
|---|---|---|---|
| SG-2 defaults (Week 5) | **9 / 287 (3%)** | 278 | `extreme_pose_yaw` 244, `too_small` 177 |
| `sg2_relaxed.json` | **110 / 287 (38%)** | 177 | `extreme_pose_yaw` 166 |

A 12x increase in faces reaching the recognizer, from threshold values alone. `too_small` drops
from 177 to 1.

**This is a proposal to SG-2, not a decision.** Relaxing a quality gate trades recognition
accuracy for coverage, and only SG-2 and SG-3 together can measure that trade-off (does a
24-px, 40°-yawed face recognise correctly, or does it just produce confident nonsense?). The
number SG-2 needs from this gate is: **at their current thresholds, the system can mark at most
3% of visible students present.**

The remaining `extreme_pose_yaw=166` is not a threshold problem but a **camera-placement**
problem, and belongs to SG-6: a camera at the front of the room would see faces instead of the
tops of heads.

## 5. Caveats
* Attendance output is still meaningless (everyone "Absent"): SG-3's gallery is the 4 cartoon
  mock students. Real enrollment needs `datasets/tools/build_named_gallery.py` plus the roster —
  52 photos are converted and checked, the ID mapping is SG-3's and the team's to fill in.
* 3.6 FPS on a MacBook CPU is **not** a system performance claim. Jetson numbers are Labs 9-10.
* 12 sampled frames is a smoke test of the integration, not a measurement of the system.
* `--every`/`--start` sample a recording; a live camera cannot seek. SG-6 should decide whether
  the deployed system processes every frame or samples.

## 6. Evidence
* `integration/output/attendance.json` — written by the run above
* `evaluation/sg1_cr29_lab6.md`, `evaluation/sg1_cr29_lab7.md` — the detector evidence behind
  the `--detector yunet --score 0.5` choice
* `datasets/raw/cr29_2026-10-06/demo/frame_0003_compare.jpg` — Haar vs YuNet vs SCRFD on one
  real frame, generated by `python module_sg1/make_demo_images.py` (**gitignored: it shows
  identifiable classmates**)
