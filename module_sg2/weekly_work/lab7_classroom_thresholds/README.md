# Lab 7 — Improved Module & Robustness (SG-2)
Deliverable: find where the module fails on real data, measure the fix, and say what it
costs.

## 1. The failure, found by Integration Gate 1
Running the real pipeline on our lecture recording, SG-2 **rejected 97.5% of the faces
SG-1 detected**. Not a crash, not a contract violation - a module working exactly as
configured, with a configuration tuned on the wrong thing.

Week 5 tuned the thresholds on 14 portrait photographs: faces several hundred pixels
wide, lit from the front, looking at the lens. SG-1's Lab 6 measurement of our actual
classroom says the opposite: **every face is 22-81 px wide, median 36 px, and the camera
is an overhead rear-corner CCTV so almost nobody faces it.**

`min_face_size` was **40**. More than half our faces are smaller than that *by
construction*. `max_yaw_dev` was **0.22**, which asks for a near-frontal head.

## 2. The experiment
Sweep the two thresholds responsible over **314 real detections** from 12 frames of the
recording, holding everything else fixed:

```bash
python module_sg2/sweep_classroom.py --video "Class Dataset/CR # 29 ... .mp4"
```
Full table: [`evaluation/sg2_cr29_thresholds.md`](../../../evaluation/sg2_cr29_thresholds.md)

| min_face_size \ max_yaw_dev | 0.22 | 0.30 | 0.45 | 0.60 | 1.00 (off) |
|---|---|---|---|---|---|
| **40** (Week 5 default) | **2.5%** | 4.5% | 13.4% | 23.9% | 32.5% |
| 32 | 4.1% | 9.6% | 28.0% | 43.3% | 58.6% |
| 24 | 8.3% | 17.5% | 43.9% | 62.7% | 84.1% |
| 22 | 8.6% | 18.8% | 45.5% | 64.3% | 86.0% |
| 16 | 8.6% | 18.8% | 45.5% | 64.3% | 86.0% |

(share of 314 real faces accepted)

## 3. What we learned
* **Yaw is the binding constraint, not size.** Dropping `min_face_size` from 40 to 16
  while leaving yaw at 0.22 moves acceptance from 2.5% to only 8.6%. Relaxing yaw from
  0.22 to 0.60 at the same size moves it from 2.5% to 23.9%. Both together reach 64%.
* **Below 22 px nothing changes** (the 22 and 16 rows are identical) because SG-1's own
  detector produces almost no box narrower than 22 px. There is no point lowering the
  floor past what detection delivers - a useful negative result that saves tuning effort.
* **The dominant rejection reason stays `extreme_pose_yaw` in almost every cell.** This
  is not a threshold problem with a threshold answer: a 2-D rotation cannot turn a head
  that points away from the lens. **It is a camera-placement problem**, and it belongs to
  SG-6. A camera at the front of the room would change this table more than any tuning.
* **A real bug surfaced while running this.** `quality_score()` divides by `min_blur` and
  `min_contrast`, so a configuration that sets either to 0 - a legitimate way to say "do
  not reject on this" - crashed with `ZeroDivisionError`. SG-3's size experiment needs
  exactly that configuration. Fixed in `sg2_quality_align.py` by guarding the division;
  `test_sg2_interface.py` still passes.

## 4. Decision
**Propose** `min_face_size=22, max_yaw_dev=0.45, min_blur=25, min_contrast=12,
max_abs_roll=75` (`module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json`),
which accepts **45.5%** instead of 2.5%.

**This is a proposal, not a decision, and SG-2 should not take it alone.** Relaxing a
quality gate trades recognition accuracy for coverage. The number that settles it is
SG-3's: at 24-48 px their measurement shows enrolled students are still accepted
(false-reject 0% down to 24 px) while *strangers* are the problem, which argues for
letting small faces through and tightening the recognition threshold instead. That is
the joint experiment for Lab 11.

## 5. Limitations
* Accept rate is **not** accuracy. Nobody has labelled which classroom faces are
  recognisable, so this measures how many faces reach SG-3, not how many should.
* 314 faces from 12 frames of one lecture, one camera, one time of day.
* The sweep holds blur, contrast and roll fixed at relaxed values; their interaction with
  size and yaw is unmeasured.
* `extreme_pose_yaw` is computed from 5 landmarks. On a 24-px face those landmarks are
  themselves uncertain, so the yaw estimate the threshold acts on is noisiest exactly
  where it matters most. Measuring landmark error against face size is the obvious next
  experiment and has not been done.
