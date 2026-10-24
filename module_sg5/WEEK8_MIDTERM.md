# SG-5 — Week 8 Midterm (Stage 1) Report & Demo Script
**Module:** Attendance Decision & Validation · **Members:** Muhammad Omer Mukhtar (479787), Mahad Ahmed (455101)
**Project:** G2-A1 Automatic Class Attendance Monitoring · CS-477 · Target: Jetson Orin Nano 8GB

---

## 1. One-paragraph summary
SG-5 turns a stream of identity observations into one Present/Absent record per enrolled
student, and exists because **recognition accuracy is not attendance accuracy**: a
recogniser that is right 95% of the time per frame will still mark people present who
were never there, if single frames are trusted. Nine rule configurations across three
families - count, persistence and temporal voting - were compared on **120 labelled
synthetic sessions** with a seed-separated holdout, under an explicit error cost of
5x for a false Present. **`vote_60` was selected**: 4 false attendances against the
baseline's 8, at 95.0% accuracy and a 2.3 s mean confirmation delay. The module also now
runs inside the real pipeline on real SG-4 tracks, where it did the one thing that
matters most: given 69 tracks with no identity evidence, it marked **nobody** present.

## 2. Status against the 14-lab roadmap
| Lab | Deliverable | Status |
|---|---|---|
| 1-3 | Problem, candidates, frozen interface + gate test | Done |
| 4 | Baseline (count + duration rule) | Done |
| 5 | **Alternative rules implemented** (persistence, voting) | **Done** |
| 6 | **Quantitative comparison, 9 configurations, dev + holdout** | **Done** |
| 7 | **Robustness: failure analysis and state limits** | **Done** |
| 8 | **Integration Gate 1 - real SG-4 tracks** | **Done** |
| 9-10 | Jetson deployment & profiling | Blocked on SG-6 |
| 11-14 | Integration Gate 2 → Face-Off | Not started |

## 3. Evidence for rubric component A (15 marks)

### A1. Working prototype (7)
No dependencies beyond the Python standard library.
```bash
cd module_sg5
python -m sg5_attendance generate --output data      # 120 labelled sessions, hashed
python -m sg5_attendance demo                        # one session, live PRESENT decisions
python -m sg5_attendance evaluate                    # all 9 configurations -> results/week5/
python -m unittest discover -s tests -v              # 28 tests
python ../module_sg5/test_sg5.py                     # frozen V1 gate test
```

### A2. Primary selection and backup, with evidence (4)
| | Primary | Backup |
|---|---|---|
| Rule | **`vote_60`** - majority vote over a 5 s evidence window, ≥3 observations, confidence ≥ 0.70 | `count_n2` - present after 2 confident observations |
| False attendance (dev / holdout) | **4 / 2** | 8 / 4 |
| Missed attendance | 20 / 10 | **8 / 4** |
| Precision / recall | **92.86%** / 72.22% | 88.89% / **88.89%** |
| Accuracy | 95.00% | **96.67%** |
| Mean confirmation delay | 2.33 s | **0.39 s** |
| Why not the backup | - | `count_n2` is more accurate overall and six times faster to confirm, but it doubles false attendances. Under the project's own success criterion - "false Present ≈ 0, no stranger ever marked" - that is the wrong trade |

The selection rule is written down and applied mechanically: **minimise
`5 x false attendance + missed attendance` on development data only**, then maximise F1,
then minimise delay. The 5:1 cost is an explicit engineering assumption, not the
marking formula, and it is stated in the generated report.

Rejected: the three **persistence** configurations (identical error counts to
`count_n5_strict` but 1.6-3.5 s slower to confirm); `vote_90_strict` (28 missed
attendances for no reduction in false ones).

### A3. V1 contract and reproducibility (2)
Output matches the frozen contract and passes `interfaces/validate.py`:
one record per enrolled student with `status`, `first_seen`, `last_seen`,
`confident_frames`, `evidence_track_ids`. Datasets are generated from fixed seeds and
verified by SHA-256 before every evaluation, so the attendance metrics reproduce exactly.

### A4. Preliminary results and limitations (2)
Section 5, and `weekly_work/`.

## 4. Demo script (6 minutes)

| Time | Do | Say |
|---|---|---|
| 0:00 | `python -m sg5_attendance demo` | "One session. The student is confirmed Present after repeated confident evidence; the brief false match to an absent student is not. That is the whole module in one screen." |
| 1:30 | `python -m sg5_attendance evaluate` | "Nine configurations, three rule families, 120 labelled sessions plus a seed-separated holdout. Everything is hashed, so these numbers reproduce exactly." |
| 3:00 | Open `results/week5/week5_report.md` | "`vote_60` selected: four false attendances against the baseline's eight. We pay for it with twenty missed and two seconds of delay, and we accept that, because a false Present defeats the system and a missed one is a complaint." |
| 4:30 | `python module_sg5/test_sg5.py` | "Frozen interface gate: one record per enrolled student, no invented students." |
| 5:00 | Show the pipeline run output | "And on the real recording: SG-4 handed us 69 tracks with no identity evidence, and we marked nobody present. No evidence, no attendance." |
| 5:30 | Honesty slide | "Every attendance number here is synthetic. The real test needs recognition that works on our camera, which SG-3 has shown it does not yet." |

### Be ready to explain (both members)
* **Why a separate module at all.** Per-frame recognition accuracy and attendance
  accuracy are different things; this module is where "repeated, confident evidence over
  time" is defined and enforced.
* **The three rule families.** Count (N confident observations), persistence (evidence
  spanning T seconds), voting (majority over a window). What each one is good and bad at.
* **Why false Present is weighted 5x.** It is the error that destroys trust in the
  system; a missed Present is an annoyance the student can appeal.
* **Why PRESENT is latched** and what happens to evidence that arrives afterwards.
* **Why the holdout is weaker evidence than it looks.** It uses new seeds within the same
  scenario generator, so it tests reproducibility and seed variation, not real-world
  generalisation.
* **What `is_fresh` and `quality_valid` are for** in the observation contract, and why
  confidence is averaged rather than multiplied (it is not a calibrated probability).

## 5. Known limitations — state these first
1. **Every attendance result is synthetic.** The scenarios are ours; repeated archetypes
   do not justify a classroom accuracy claim.
2. **The holdout shares the generator.** Seed separation ≠ generalisation.
3. **Confidence is not calibrated.** SG-5 assumes higher means stronger, nothing more;
   agreeing a scale with SG-3 is outstanding.
4. **Persistent confident upstream misidentification causes false attendance** and SG-5
   cannot detect it - by construction, it only sees identity claims.
5. **A confirmed PRESENT is never revoked** if later evidence conflicts.
6. **State is in memory, one engine per session**, with hard limits that raise an error
   rather than silently dropping evidence. Restart recovery is future work.
7. **No Jetson numbers.** 0.13 ms/frame on a laptop CPU - the cheapest stage by far.

## 6. What SG-5 needs from the rest of the team
| From | What | Why it blocks us |
|---|---|---|
| **SG-3** | Recognition that works on the classroom camera, and a confidence scale we agree on | Without identities there is nothing to decide, and every number stays synthetic |
| **SG-4** | Stable track IDs on real data | Fragmented tracks split one student's evidence below any threshold |
| **Team** | Manual roll call for one recorded lecture | The only way to measure attendance accuracy for real; this is the 40-mark system metric |
| **SG-6** | Jetson timings | Expected negligible, unconfirmed |

## 7. What was repaired this week
The Week 5 upload could not run: `configs/`, `data/`, `results/` and `docs/` were never
pushed, and the code needed Python 3.10 while several of us are on 3.9.
* `from __future__ import annotations` added to every module; `Path.write_text(newline=)`
  (3.10-only) routed through a shared `write_text_lf()` helper.
* `data/` regenerated from the module's own seeded generator (120 sessions, hashed).
* `configs/` reconstructed: nine experiment configurations across the three rule
  families, plus `baseline_count.json`, `persistence_2s.json` and `recommended.json`.
* Result: **28/28 unit tests pass**, `evaluate` runs end to end, and the module is in
  SG-6's automated integration check.

The missing `docs/` folder described in the README (study guide, attendance policy,
requirements matrix) is **still missing** and is SG-5's to restore.

## 8. Files
| Path | What |
|---|---|
| `sg5_attendance/` | engine, models, io, synthetic data, evaluation, CLI |
| `configs/experiments/*.json` | the nine compared configurations |
| `configs/recommended.json` | the selected candidate (`vote_60`) |
| `data/` | 120 labelled synthetic sessions + SHA-256 manifest (regenerate with `generate`) |
| `results/week5/` | `metrics.json`, `metrics.csv`, `week5_report.md`, selected configuration |
| `weekly_work/` | per-lab write-ups |
| `attendance.py` | the Lab 3/4 baseline decider used by the pipeline |
