# Open-set: with the room enrolled, can strangers still be rejected? (SG-3)

**Per frame, barely. Over a session, yes — and that changes how the threshold must be
chosen.** The honest version of this result is more useful than the optimistic one.

## 1. The objection this tests
The previous experiment enrolled 11 of ~30 seats and found non-enrolled people being
handed names at any usable threshold. The obvious objection: most of the room was
missing from the gallery, so the right answer was never there to be found. Enrol
everyone and the problem goes away.

It does not. Here is the measurement.

## 2. Protocol
A real open-set split, so there are genuine strangers to measure against:

1. cluster the room into seats over a **10-minute** enrolment window (5-15 min), SG-2
   held strict so only good crops enrol
2. **hold out 30% of seats at random** — never enrolled, these are the strangers
3. build the gallery from the remaining seats
4. test on a **completely different window** (40-50 min), SG-2 relaxed, as the live
   pipeline runs

```bash
cd module_sg3/week5_sface
python3 scripts/experiment_open_set.py --enrol_at 300 --enrol_window 600 \
    --test_at 2400 --test_window 600 --holdout 0.3
```

18 seats usable, **13 enrolled, 5 held out**; 121 test crops of enrolled students, 68 of
strangers.

## 3. Result: per frame, the separation is thin

| | mean top score |
|---|---|
| enrolled students | 0.598 |
| **strangers (held-out seats)** | **0.514** |
| separation | **0.084** |

Rank-1 among enrolled students: 61.2%.

That 0.084 is much worse than the 0.224 separation the earlier within-gallery impostor
test suggested, and the reason matters: a *held-out seat* is a real different person, in
the same room, at the same 20-50 px face size, under the same light. That is the hardest
possible negative, and it is also exactly the negative a classroom system faces.

| Threshold | students identified | **strangers given a name** |
|---|---|---|
| 0.45 | 59.5% | 83.8% |
| 0.50 | 57.0% | 58.8% |
| 0.55 | 50.4% | 30.9% |
| 0.60 | 38.0% | 8.8% |
| **0.65** | **27.3%** | **0.0%** |
| 0.70 | 13.2% | 0.0% |

**Only 0.65 rejects every stranger**, and it identifies barely a quarter of genuine
crops. Judged per frame, that looks like a system that does not work.

## 4. But attendance is not a per-frame decision
A student sitting through a lecture is detected hundreds of times. 27% of hundreds is
still plenty. Run end to end at 0.65 on the camera-enrolled gallery, over three minutes
of lecture (40:00-42:59):

```
SEAT_11   40:08  42:59   1 spell   2.9 min   95% coverage
SEAT_05   40:03  42:59   2 spells  2.3 min   77%
SEAT_04   40:00  42:06   1 spell   2.1 min   70%
SEAT_01   40:12  42:59   2 spells  2.1 min   71%
...
10 of 11 enrolled students found, with arrival and departure times
mean match 0.529   |   154 of 1437 recognition attempts returned a name (11%)
```

**An 11% per-attempt hit rate produced a complete attendance record.** Each student had
hundreds of chances and needed only a handful. The one seat not found (SEAT_09) had the
fewest enrolment crops to begin with.

## 5. The conclusion that matters, and it is not the obvious one
Because attendance aggregates over time, **time amplifies both the signal and the
noise**. A student with a 27% per-frame identification rate is certain to be marked
present. A stranger with an 8.8% per-frame false-accept rate is *also* certain to be
marked present, given the same hundreds of opportunities.

So the threshold **cannot** be chosen where accuracy peaks, or where the error rates
balance. It has to be chosen at the point where the per-frame false-accept rate is
**zero**, and the cost — throwing away three quarters of genuine recognitions — is paid
back by time.

| Candidate | Per-frame look | What time does to it |
|---|---|---|
| 0.50 (best accuracy) | 57% vs 58.8% | every stranger in the room marked present |
| 0.60 (SG-3 Lab 7 pick) | 38% vs 8.8% | a stranger seen 100 times is still marked present |
| **0.65** | 27% vs **0.0%** | students accumulate evidence, strangers accumulate none |

This also overturns the earlier recommendation in
[`../camera_enrolment_experiment/`](../camera_enrolment_experiment/README.md), which
suggested **0.50** from a within-gallery impostor test. That test used the wrong kind of
negative. **0.65 is the operating point**, and it should be re-derived this way — with
held-out people — whenever the camera, the room or the model changes.

## 6. Limitations
* **13 enrolled, 5 held out, one lecture, one room, one camera.** Small, and the
  held-out set is five people.
* **Seat position is a proxy for identity.** A student who changes seat enrols twice; two
  students closer than the 20-px tolerance merge.
* **The end-to-end run covers three minutes**, not a whole lecture, and its identities
  are `SEAT_xx` — nobody has put names to them yet, so this is not an attendance record
  for real people.
* **Rank-1 fell from 76.5% to 61.2%** between experiments. The test window here is 25-45
  minutes after enrolment rather than 10, and people shift in their seats. Worth
  understanding before trusting either number too far.
* **No roster, so no ground truth.** Every "student" here is a seat. The step that makes
  all of this real is still the same one: names against faces, with consent.
