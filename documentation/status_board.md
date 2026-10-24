# Weekly Status Board
GREEN = on track · AMBER = at risk · RED = blocking integration

| Week / Lab | SG-1 | SG-2 | SG-3 | SG-4 | SG-5 | SG-6 | Notes / blockers |
|---|---|---|---|---|---|---|---|
| Lab 3 | | | | ⚠️ AMBER (no survey response) | | ⚠️ AMBER (no survey response) | contact SG-4/SG-6; escalate to instructor if silent |
| Week 5 | ✅ GREEN | ✅ GREEN | 🟡 AMBER (work on an unmerged branch) | 🔴 RED (no commits) | 🔴 RED (no commits) | 🔴 RED (no commits) | 2 of 6 sub-groups merged Week 5 work to `main` |
| **Week 8 (midterm)** | ✅ GREEN | ✅ GREEN | ✅ GREEN | ✅ GREEN | 🟡 AMBER | 🔴 **RED** | every module now reaches Lab 8 on real data; see below |

## Week 8 detail

| SG | Where it stands | The one thing that would move it |
|---|---|---|
| **SG-1** Detection | Labs 1-8 complete. Ships YuNet @0.5 native: P 0.964 / R 0.976 / F1 0.970 on 83 hand-checked faces from our own lecture. Integration Gate 1 passed. [Midterm report](../module_sg1/WEEK8_MIDTERM.md) | Jetson access (Labs 9-10) — blocked on SG-6 |
| **SG-2** Quality/Align | Labs 6-8 done. Config E confirmed on 154 variants of our own faces (tilt 18.4° → 1.8°). Upload damage repaired (issues 1-4 closed). Thresholds swept on 314 real classroom faces: **defaults accept 2.5%** | Agree the deployment thresholds with SG-3, using SG-3's size evidence |
| **SG-3** Recognition | Labs 6-8 done on real faces. cosine 0.60 gives **FAR 0.0%** with zero wrong identities. Found that the 52 photos are 2 captures per student, and that **portrait enrolment does not transfer to our camera** | Re-enrol through the classroom camera; fill `roster.csv` |
| **SG-4** Tracking | Labs 4-8 done. SORT and ByteTrack implemented and **measured as worse** than the baseline on seated students; `max_missed=15` cuts ID switches 6 → 2 | Identity voting still untested — needs SG-3 working on this camera |
| **SG-5** Decision | Package repaired (Python 3.9, regenerated `data/`, reconstructed `configs/`); 28/28 tests pass; 9 rules compared, `vote_60` selected | **All results are still synthetic.** Needs a manual roll call, and `sg5_attendance` wired into the pipeline |
| **SG-6** Jetson/Integration | `check_integration.py` written (CI was failing on a file that did not exist), 9/9 checks pass, real CPU baselines recorded, whole-system profile measured (2.7 FPS). **The Jetson has still not been booted** | Boot it and record one benchmark row. Rubric component C, and it blocks Labs 9-14 for everyone |

## Cross-team blockers (midterm rubric risk)
1. **No Jetson numbers at all** — rubric component C, 5 marks, and Labs 9-14 all depend on it.
2. **Enrolment photographs do not transfer to the classroom camera.** Real crops score 0.237
   against the gallery; two *different* people score 0.240. Until enrolment is captured through
   the deployment camera, no end-to-end attendance number can be valid.
3. **No attendance ground truth** — `roster.csv` is empty and no lecture has a manual roll call,
   so the 40-mark integrated-system metric has no evidence at all.
4. **Camera placement** — 431 of 809 real faces fail SG-2's yaw check because the camera looks
   at the tops of heads. Same root cause as blocker 2.
5. **Project board and meeting minutes** — both named in rubric component B, both still empty.
   The board CSV is ready to import; the meeting agenda exists with no minutes.

Full midterm pack: [`WEEK8_MIDTERM_TEAM.md`](WEEK8_MIDTERM_TEAM.md).
