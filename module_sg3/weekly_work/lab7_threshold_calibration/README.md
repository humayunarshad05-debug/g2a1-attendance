# Lab 7 — Improved Module & Robustness (SG-3)
Deliverable: choose the operating point on evidence, and find out how the module behaves
at the face sizes the classroom actually produces.

## 1. The question
SG-1 measured that every face in our lecture recording is 22-81 px wide, median 36 px,
with none above 80. SG-2's gate currently throws most of them away for being too small.
Before anyone argues about that threshold, somebody has to answer: **does recognition
still work at 24 px?**

## 2. Behaviour by condition
128 probes, pooled across splits, at the tutorial threshold so that the *shape* of the
failure is visible rather than hidden behind a rejection.

```bash
python scripts/analyse_by_condition.py --predictions results/verified/all_predictions.csv \
       --out results/verified/by_condition.md
```

| Condition | n | accuracy | FAR | FRR | wrong identity |
|---|---|---|---|---|---|
| size_112px | 16 | 0.812 | 0.333 | **0.000** | 0 |
| size_64px | 16 | 0.812 | 0.333 | **0.000** | 0 |
| size_48px | 16 | 0.875 | 0.222 | **0.000** | 0 |
| size_40px | 16 | 0.812 | 0.333 | **0.000** | 0 |
| size_32px | 16 | 0.812 | 0.333 | **0.000** | 0 |
| size_24px | 16 | 0.750 | 0.444 | **0.000** | 0 |
| blur_48px | 16 | 0.812 | 0.333 | **0.000** | 0 |
| tilt20_48px | 16 | 0.750 | 0.333 | 0.143 | 0 |

**The false-reject rate is 0.000 all the way down to 24 px.** Shrinking a face to a
twentieth of its original area does not stop SFace recognising someone it has enrolled.
False *accepts* stay flat at roughly a third across every size, which is the threshold's
doing, not the resolution's. Only 20° of tilt costs anything at all (FRR 0.143), and
that is SG-2's alignment working less well on a rotated small face.

This is the number SG-2 needs: **small faces are not the problem. Strangers are.**

## 3. Threshold sweep
Chosen on validation; the table below is the pooled view for the report.

| threshold | accuracy | FAR | FRR | wrong identity |
|---|---|---|---|---|
| 0.30 | 0.664 | 0.583 | 0.000 | 1 |
| 0.40 | 0.875 | 0.208 | 0.018 | 0 |
| 0.45 | 0.914 | 0.139 | 0.018 | 0 |
| **0.50** | **0.930** | 0.056 | 0.089 | 0 |
| 0.55 | 0.914 | 0.028 | 0.161 | 0 |
| **0.60** | 0.836 | **0.000** | 0.375 | 0 |
| 0.65 | 0.742 | 0.000 | 0.589 | 0 |
| 0.70 | 0.641 | 0.000 | 0.821 | 0 |

**0.60 is the lowest threshold in the swept range with a false-accept rate at or below
1%.**

## 4. Decision
**Ship cosine ≥ 0.60. Backup: 0.50.**

Accuracy peaks at 0.50 (0.930 against 0.836), and we are deliberately not taking it,
because the two errors have different costs in this system:

* a **false accept** marks a stranger present - the one outcome the project's success
  criteria forbid outright, and it is invisible to everyone downstream, because SG-4 will
  happily vote a confident wrong identity into a track;
* a **false reject** loses one frame of evidence for a student who appears in hundreds,
  and SG-4's identity voting plus SG-5's count/persistence rules exist precisely to
  absorb that.

So the per-face reject rate of 37.5% is affordable **if** SG-4/SG-5 confirm it. The
condition to fall back to 0.50 is explicit: if a student present for a whole lecture is
not marked Present because too few frames survived the threshold, the trade was wrong.
That experiment needs SG-4 running on real data, which now exists.

## 5. Robustness still untested
* **Blur and tilt are simulated**, one level each. Real motion blur from a student
  turning, and real low light, are not covered.
* **No lighting variation at all.** Every photo is daylight against a white wall.
* **One enrolment image per student.** 3-5 per student, and especially one captured
  through the deployment camera, is the single most likely improvement - see Lab 8.
* **No spoof/liveness protection**, and none planned. A printed photograph would be
  accepted.
* **The gallery holds 7 people.** A false accept has 7 chances to find a wrong match; a
  realistic 45-student gallery gives it 45. FAR will get worse with a full roster, not
  better, so 0.60 may need to go up.
