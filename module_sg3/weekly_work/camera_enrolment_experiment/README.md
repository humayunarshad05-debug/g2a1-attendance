# Does enrolling from the classroom camera fix recognition? (SG-3)

**Yes. Portrait enrolment carries no usable signal; camera enrolment separates people
with 74% rank-1 accuracy. The threshold has to move from 0.60 to 0.50.**

This turns integration issue 10 from a recommendation into a measurement.

## 1. The question
SG-3's Lab 8 measured that our phone-portrait gallery does not transfer to the
classroom camera: real crops scored 0.336 against it, while two *different* people
score ~0.24 and a genuine portrait pair scores 0.68-0.86. The standing advice was
"enrol through the deployment camera instead" — sensible, and entirely untested.

## 2. How you measure it without knowing anyone's name
Recognition only needs to know whether two crops are the **same person**, not who they
are. In a lecture, seat position supplies exactly that: a face in the same place ten
minutes later is the same student.

1. sample frames from an **early** window and a **late** window, minutes apart
2. cluster every detection by position — one cluster = one seat = one person
3. keep the seats that appear in **both** windows
4. build a gallery from the **early** crops, probe with the **late** crops
5. genuine = probe against its own seat; impostor = probe against every other seat

Enrolment and probe crops are then minutes apart, from different frames, with different
pose and expression — the same separation the portrait experiment had, except both
sides now come from the deployment camera.

```bash
cd module_sg3/week5_sface
python3 scripts/experiment_camera_enrolment.py --enrol_at 600 --probe_at 1500
```

## 3. Result

Same probe crops, scored against two different galleries:

| | camera-enrolled | portrait-enrolled |
|---|---|---|
| genuine (same person) mean | **0.555** | no labels available |
| impostor (different person) mean | 0.331 | — |
| **separation** | **0.224** | — |
| best match for a probe, mean | **0.555** | **0.329** |
| rank-1 (correct person out of 11) | **74.4%** | n/a |

**The portrait gallery's *best* match (0.329) sits at the level of a deliberately
*wrong* match in the camera gallery (0.331).** Its best guess carries about as much
information as picking the wrong person on purpose. That is what "does not transfer"
means, stated as a number.

### It is not an artefact of the two windows being close together

| Enrol → probe | Seats compared | Genuine | Impostor | Separation | Rank-1 |
|---|---|---|---|---|---|
| 5 min apart | 10 | 0.532 | 0.338 | 0.194 | 79.1% |
| 15 min apart | 11 | 0.555 | 0.331 | 0.224 | 74.4% |
| 20 min apart | 12 | 0.534 | 0.349 | 0.185 | 75.2% |
| 35 min apart | 7 | 0.484 | 0.279 | 0.206 | 75.7% |

Flat from 5 to 35 minutes. If this were near-duplicate frames flattering the result,
the 35-minute row would collapse. It does not.

## 4. The threshold has to move
A camera-enrolled gallery lives in a different score range from a portrait one, so the
operating point SG-3 chose in Lab 7 (cosine 0.60, picked because it gave FAR 0.0% on
portraits) is **wrong for this deployment** — it would throw away more than half of all
genuine matches.

| Threshold | genuine accepted | false accepts |
|---|---|---|
| 0.35 | 84.6% | 42.5% |
| 0.40 | 81.5% | 26.0% |
| 0.45 | 77.4% | 12.8% |
| **0.50** | **69.7%** | **4.5%** |
| 0.55 | 56.9% | 0.7% |
| 0.60 (Lab 7 choice) | 44.1% | 0.1% |
| 0.65 | 28.2% | 0.0% |

**0.50 is the lowest threshold keeping false accepts at or below 5%** on *this* test.

> **Superseded — do not use 0.50.** This sweep's "impostors" are other people already
> *inside* the gallery, which is the easy case. A later experiment with proper held-out
> people ([`../open_set_experiment/`](../open_set_experiment/README.md)) found real
> strangers scoring 0.514 against enrolled students' 0.598, and **only 0.65 rejects all
> of them**. Because attendance aggregates over hundreds of frames, a threshold with a
> small but non-zero false-accept rate still marks strangers present. Use **0.65**.

## 4b. Built it for real — and found the limit

`datasets/tools/build_camera_gallery.py` enrols from the camera for real: it samples a
window of the lecture, clusters by seat, keeps seats with enough good crops (SG-2 held
**strict** here, because enrolment wants the best crops, not all of them), averages the
embeddings, and writes a **label sheet** so a human can put names to `SEAT_01 ...` in
one pass. From minutes 10-13 it enrolled **11 seats from 128 crops**.

Tested on minutes 20-35, well outside the enrolment window:

| | portrait gallery | camera gallery |
|---|---|---|
| crops at **enrolled** seats, mean top score | 0.313 | **0.603** |
| rank-1 (correct seat) | — | **76.5%** |

That is the fix working: for someone who is enrolled from the camera, the score nearly
doubles and three quarters of matches land on the right person.

**But open-set rejection is still weak, and this is the part not to skip.** Only 11 of
the ~30 people in the room were enrolled, so 107 of the 209 crops are of people who are
**not in the gallery at all** and should come back UNKNOWN. They don't:

| Threshold | enrolled accepted | **strangers wrongly accepted** |
|---|---|---|
| 0.363 | 99.0% | **90.7%** |
| 0.45 | 95.1% | **55.1%** |
| 0.50 | 91.2% | **38.3%** |
| 0.55 | 70.6% | 19.6% |
| 0.60 | 45.1% | 9.3% |

A non-enrolled person's best match averages **0.475** — far above the 0.331 that a wrong
match inside the gallery scores. Real different people, in the same room through the
same camera, are much harder to reject than the earlier within-gallery impostor test
suggested.

Two things follow. First, **enrol everyone**: most of these false accepts exist because
the right answer was not in the gallery to be found. Second, **the threshold still has
to be calibrated against a roster**, because no setting in that table is simultaneously
safe and useful while a third of the room is unenrolled.

## 5. What follows
1. **Re-enrol from the camera, for EVERY student.** `datasets/tools/build_camera_gallery.py`
   does the work and produces a label sheet; naming 30 seats is a two-minute job. Partial
   enrolment is worse than it looks - section 4b shows unenrolled people being handed
   names at any usable threshold.
2. **Re-calibrate the threshold to ~0.50**, not 0.60, and re-run the Lab 7 sweep on
   camera-enrolled data.
3. **Keep the portraits** for the roster and for human verification — they are still how
   a person is matched to a name.
4. Only then is an end-to-end attendance number worth measuring against a roll call.

## 6. Limitations — these matter
* **Seat position is a proxy for identity.** A student who changes seat becomes two
  "people" (which makes the measured separation *pessimistic*); two students sitting
  closer than the 22-px clustering tolerance merge into one (which makes it
  *optimistic*).
* **7-12 seats per run.** Small. The consistency across four time separations is what
  gives the result its weight, not any single row.
* **This cannot say who anyone is.** It measures whether the camera can tell people
  apart, not which name belongs to which face. The roster is still required.
* **One lecture, one room, one camera, daylight.** Everything in this project is.
* **Genuine scores (0.48-0.56) remain below the portrait-to-portrait range
  (0.68-0.86).** CCTV crops are 22-80 px; they will never match portrait quality. The
  point is that they separate *people*, which is all attendance needs.
