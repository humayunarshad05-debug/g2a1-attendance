# Can we recognise the turned-away and blurred faces? (SG-3)

**Two obvious fixes were tested. Both made it worse. The information is not in the
crop, and no matching trick puts it there.**

## 1. First, a correction to the question
Turned and blurred faces **are** being detected. SG-1 finds them — they are the red
boxes on screen. What happens to them is:

| | share of all detections |
|---|---|
| SG-1 detects | 100% |
| SG-2 rejects for **yaw** (turned away) | **57%** |
| SG-2 rejects for darkness | 7% |
| reaches SG-3 | ~40% |

So this is not a detection problem. The question is what to do with a face that *is*
detected but is pointing away from the camera.

## 2. Two ideas worth testing
**Enrol a wider range of poses.** Enrolment uses SG-2 **strict** (`max_yaw_dev 0.30`),
so every gallery entry is near-frontal. If a probe is a profile and the gallery is all
frontal, there is nothing profile-shaped to match. Widening to `max_yaw_dev 0.60` and
loosening blur/contrast raised the enrolment set from **457 to 1331 crops**.

**Stop averaging the gallery.** `build_gallery` averages each student's crops into one
centroid; averaging a frontal and a profile embedding gives a vector resembling neither.
Keeping every crop as its own exemplar and scoring by the **best** match should suit a
multi-pose gallery better.

Both evaluated on the held-out open-set protocol from
[`../open_set_experiment/`](../open_set_experiment/README.md), scored at the only
operating point attendance can use: the threshold where **no held-out stranger is ever
accepted**.

```bash
cd module_sg3/week5_sface
python3 scripts/experiment_aggregation.py
```

## 3. Result: the current setup already wins

| enrolment / matching | rank-1 | genuine | stranger | zero-FAR threshold | **identified there** |
|---|---|---|---|---|---|
| **strict + mean (current)** | 61.2% | 0.598 | 0.514 | 0.63 | **30.6%** |
| strict + max exemplars | 61.2% | 0.588 | 0.516 | 0.66 | 18.2% |
| wide + mean | 59.7% | 0.607 | **0.571** | 0.78 | **0.6%** |
| wide + max exemplars | 59.1% | 0.599 | 0.570 | 0.76 | 0.0% |

### Why wide enrolment backfires
It does raise the genuine score — 0.598 → 0.607, as predicted. But it raises the
**stranger** score far more: 0.514 → **0.571**. A gallery stuffed with profile and
blurry crops matches *everyone's* profile and blurry crops, because what a 30-px
turned face mostly encodes is hair, skin tone and head shape — features many students
share. The gallery becomes generic, the margin collapses, and the zero-false-accept
threshold has to climb to 0.78, where almost nothing genuine survives: **30.6% → 0.6%**.

### Why max-over-exemplars backfires
Taking the maximum over many exemplars gives the *stranger* more chances to find one
lucky match too. Max raises both distributions, and it raises the tail of the stranger
distribution hardest, which is exactly the tail a zero-false-accept threshold is set by.

## 4. What this means
A 20-50 px face pointing away from the camera does not contain enough identity
information to be matched safely. That is a property of the image, not of the gallery
or the matcher, and it is why both fixes fail in the same direction: they trade a
little genuine signal for a lot of stranger noise.

**What actually works, in order of effect:**

1. **Camera placement (SG-6).** 57% of detections are rejected for yaw because the
   camera looks at the backs of heads from the rear corner. A camera at the front of
   the room converts most of those into frontal faces — it attacks the cause rather
   than the symptom, and it is the single biggest number in the funnel.
2. **Time aggregation — already in place.** A student does not need every frame, only a
   few good ones. At 30.6% per-crop identification, an end-to-end run over a lecture
   still found 10 of 11 students with arrival and departure times. Tracking carries the
   identity across the frames where the face is turned.
3. **More frontal enrolment crops per student.** More *frontal* coverage of lighting
   and expression helps; more *pose* coverage does not, as measured above.

**What to stop considering:** widening the enrolment pose gate, and exemplar matching.
Both are tested and both are worse.

## 5. Limitations
* 13 enrolled seats, 5 held out, one lecture, one room, one camera.
* Seat position is the identity proxy throughout.
* Only two aggregation strategies tested (mean centroid, max exemplar). A per-pose
  sub-gallery with an explicit pose classifier was not tried and is the obvious next
  thing if anyone wants to push this.
* SFace is the only model tested. A model trained with heavy pose augmentation might
  behave differently; that is a Lab 6-style model comparison, not a tuning change.
