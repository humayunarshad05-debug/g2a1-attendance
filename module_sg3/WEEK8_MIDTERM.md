# SG-3 — Week 8 Midterm (Stage 1) Report & Demo Script
**Module:** Student Face Recognition · **Members:** Mudassar Shakeel (454982), Taha Mahmood (454573)
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

---

## 1. One-paragraph summary
SG-3 turns an aligned face into a student ID or `UNKNOWN`. The Week 5 report had
**every real-face cell marked "Not Verified"** because no real data existed. It does
now. Using our own enrollment photos we built a human-verified identity map, enrolled 7
students from one capture and probed them with a **different** capture, with 9 more
students held out as strangers. SFace makes **zero wrong-identity errors** at any
setting, and the upstream tutorial default of cosine 0.363 has a **false-accept rate of
30-36%** - one stranger in three given a student's name. At cosine **0.60 the
false-accept rate is 0.0% on both splits**. The hard finding is elsewhere: classroom
crops from the recording score **0.237** against the portrait gallery, which is
indistinguishable from the 0.240 that two *different* people score. **Enrollment
photographs do not transfer to our CCTV camera**, and that, not the threshold, is what
has to be solved before attendance can work.

## 2. Status against the 14-lab roadmap
| Lab | Deliverable | Status |
|---|---|---|
| 1-3 | Problem, candidates, frozen interface + gate test | Done |
| 4 | Baseline (raw-pixel matching) | Done |
| 5 | SFace implementation, threshold trial configs | Done (synthetic/placeholder only) |
| 6 | **Quantitative comparison on real faces** | **Done** |
| 7 | **Threshold calibration + behaviour by face size** | **Done** |
| 8 | **Integration Gate 1 - real recognition in the pipeline** | **Done** |
| 9-10 | Jetson deployment & profiling | Blocked on SG-6 |
| 11-14 | Integration Gate 2 → Face-Off | Not started |

## 3. Evidence for rubric component A (15 marks)

### A1. Working prototype (7)
```bash
cd module_sg3/week5_sface
python scripts/download_models.py                      # verifies pinned SHA-256
python -m unittest discover -s tests -v                # 11 tests
python3 ../../datasets/tools/build_named_gallery.py    # gallery from the named photo folders
python scripts/enroll.py --input data/private/verified/enroll \
       --gallery galleries/verified.json --aligned
python scripts/experiment.py --configs configs/sface_cosine.json configs/sface_strict.json \
       --galleries galleries/verified.json galleries/verified.json \
       --manifest data/private/verified/manifest.csv --split validation \
       --output results/verified/validation
python scripts/analyse_by_condition.py --predictions results/verified/all_predictions.csv
```

### A2. Primary selection and backup, with evidence (4)
| | Primary | Backup |
|---|---|---|
| Model / setting | **SFace, cosine ≥ 0.60** | SFace, cosine ≥ 0.50 |
| False accept (stranger given a name) | **0.0%** validation and test | 5.6% |
| False reject (student called UNKNOWN) | 19.0% validation / 48.6% test | 8.9% |
| Wrong identity | **0** | **0** |
| Overall accuracy | 0.836 | **0.930** |
| ms per face | 7.1 | 7.3 |

**0.60 is chosen even though 0.50 is more accurate**, because the two errors are not
equal: a stranger marked present defeats the entire system, while a student rejected in
one frame is recovered by SG-4's voting over the hundreds of frames in which they
appear. The backup, 0.50, is for the case where SG-4 and SG-5 show the voting cannot
absorb a 48% per-face reject rate.

Rejected: **cosine 0.363** (the OpenCV Zoo tutorial value - 30-36% false accept, unusable
for attendance); **normalised L2 at the equivalent radius** (measured identical to cosine
0.363 to three decimals, which confirms the claim in SG-3's own documentation that the
metric change is decision-equivalent and buys nothing); **raw-pixel baseline** (Lab 4,
mock data only).

### A3. V1 contract and reproducibility (2)
`sg3/team_adapter.py` implements the frozen contract (`face_id` + 112x112 BGR →
`student_id`/`UNKNOWN` + confidence) and is what `integration/run_pipeline.py` calls.
Models are pinned by SHA-256 in `models/manifest.json` and verified on download.

### A4. Preliminary results and limitations (2)
Section 5, and `weekly_work/`.

## 4. Demo script (7 minutes)

| Time | Do | Say |
|---|---|---|
| 0:00 | `python -m unittest discover -s tests` | "Eleven tests, no network, no models needed." |
| 0:45 | Show `data/private/identity_groups.json` | "First real finding, and it is a data one. The 52 photos are not one per student - people were photographed twice, frontal and profile. Scored naively, a student's own second photo counts as a stranger being accepted and every number is wrong." |
| 2:00 | Open `results/verified/validation/comparison.md` | "Seven students enrolled from capture A, probed with capture B. Nine never enrolled. At the tutorial default, 30% of strangers get a name. At 0.60, zero." |
| 3:30 | Open `results/verified/by_condition.md` | "By face size: enrolled students are still accepted at 24 px. Recognition of people we know survives shrinking. False accepts are flat at ~33% across sizes - the error is the threshold, not the resolution." |
| 5:00 | Show the threshold sweep | "0.50 gives the best accuracy. We ship 0.60 anyway, because a false Present is the one error the project forbids, and SG-4's voting can recover a rejection." |
| 6:00 | Show the domain-gap number | "And the one that matters most: classroom crops score 0.237 against this gallery. Two different people score 0.240. The portraits do not transfer to the CCTV camera." |
| 6:45 | Honesty slide | "Seven students, one session, one wall. Pseudonymous IDs. The roster is not filled in." |

### Be ready to explain (both members)
* **Embedding, cosine similarity, open-set rejection** - and why a classifier with one
  class per student would be the wrong design (retraining whenever someone joins, and no
  way to say "unknown").
* **Why FAR matters more than FRR here.** False accept = someone marked present who was
  not there. False reject = one frame lost out of hundreds, which voting absorbs.
* **Why we report wrong-identity separately from FAR and FRR.** A system can have a
  flattering FAR while confidently swapping two students. Ours is 0, and that is only
  visible because it is counted separately.
* **Why L2 and cosine give identical numbers.** For unit-length embeddings the two are
  monotonically related; the "L2 configuration" is a correctness check, not an
  improvement.
* **Why the identity map was needed** and how it was made: similarity proposed pairs, a
  human checked every one, ambiguous chains were excluded rather than guessed.
* **What the domain gap means for the project.** Either enrollment moves to the
  classroom camera, or the camera moves to where faces look like the enrollment photos.

## 5. Known limitations — state these before anyone asks
1. **7 enrolled students and 9 strangers.** Small. A single student moves FRR by 14%.
2. **Pseudonymous identities.** `roster.csv` has no IDs or consent recorded, so no result
   here can be attached to a person.
3. **One capture session, one wall, one light.** Enrollment and probe differ in pose, not
   in day, camera or lighting.
4. **The size sweep shrinks portraits; it does not photograph people from far away.** It
   isolates face size honestly, but a 32-px portrait is not a 32-px CCTV face - as the
   domain-gap measurement shows.
5. **Validation and test are split by condition, not by person**, so the test split is
   harder than validation by construction (its conditions are 24/40/64 px, blur and
   tilt). That is why test FRR (48.6%) exceeds validation FRR (19.0%).
6. **7 photos excluded as ambiguous** - chains of people in similar glasses the verifier
   could not separate.
7. **No Jetson numbers.** 7 ms per face is a laptop CPU.

## 5b. Update: camera enrolment has now been tested, and it works
The recommendation in section 6 is no longer a guess. Enrolling from the classroom
camera instead of phone portraits gives **genuine 0.555 vs impostor 0.331 and 74.4%
rank-1**, while the portrait gallery's *best* match (0.329) sits at the level of a
deliberately *wrong* match. Stable across 5-, 15-, 20- and 35-minute separations.

**The threshold must move from 0.60 to 0.50** for a camera-enrolled gallery: 0.60 would
discard 56% of genuine matches. Full write-up and the threshold sweep:
[`weekly_work/camera_enrolment_experiment/`](weekly_work/camera_enrolment_experiment/README.md).

## 6. What SG-3 needs from the rest of the team
| From | What | Why it blocks us |
|---|---|---|
| **Team** | `roster.csv`: registration number + written consent per photo | Without it every identity is a pseudonym and no attendance claim can be made |
| **Team / SG-6** | **Enrollment captured through the classroom camera**, or the camera moved | The measured gap between portrait and CCTV crops is the single biggest obstacle to the system working |
| **SG-2** | Agreement on the quality threshold | SG-3's evidence says small faces are fine and strangers are the risk, which argues for letting small faces through |
| **SG-4/SG-5** | How many accepted frames a Present decision needs | Decides whether 0.60 (FRR 48%) is affordable or we fall back to 0.50 |
| **SG-6** | Jetson timings | 7 ms/face on a laptop; SG-3 is now as expensive as SG-1 in the pipeline (103 ms/frame) |

## 7. Files
| Path | What |
|---|---|
| `week5_sface/sg3/` | the module: `backends.py`, `core.py`, `service.py`, `team_adapter.py` |
| `datasets/tools/build_named_gallery.py` | gallery from the named photo folders |
| `datasets/tools/build_camera_gallery.py` | gallery enrolled from the classroom camera |
| `week5_sface/scripts/analyse_by_condition.py` | per-size breakdown and threshold sweep |
| `week5_sface/data/private/identity_groups.json` | the human-verified identity map |
| `week5_sface/results/verified/` | comparison tables, predictions, by-condition analysis |
| `weekly_work/lab{6,7,8}_*/` | per-lab write-ups |
| `recognizer.py` | the Lab 4 raw-pixel baseline, preserved |
