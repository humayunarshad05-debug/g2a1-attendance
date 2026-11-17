# G2-A1 — Week 8 Midterm (Stage 1) Team Pack
**Automatic Class Attendance Monitoring** · CS-477 · SEECS CV Face-Off 2026
**Team lead:** Muhammad Ibraheem · **Target:** NVIDIA Jetson Orin Nano 8GB
**Stage 1: 30 marks** — A working demonstrations (15) · B GitHub & project management (10) · C Jetson & camera readiness (5)

> **Superseded on 27 Oct 2026.** This document records the state at the Week 8
> midterm, when the Jetson had not been booted. It has since been booted and
> measured: see `documentation/G2A1_Jetson_Readings.pdf`. Rubric component C is
> now met; the remaining Jetson blocker is that there is no GPU path (no CUDA
> toolkit), so all readings are CPU-only. The rest of this document stands.


---

## 1. Where the project stands in one table

| SG | Module | Reached | Headline result on our own data |
|---|---|---|---|
| **1** | Detection | Lab 8 | YuNet @0.5 native: **P 0.964 / R 0.976 / F1 0.970**, small-face recall 1.000, 72 ms |
| **2** | Quality & alignment | Lab 8 | Config E: residual tilt **18.4° → 1.8°**. But defaults accept **2.5%** of real classroom faces |
| **3** | Recognition | Lab 8 | cosine 0.60: **FAR 0.0%**, zero wrong identities. Portrait gallery **does not transfer** to our camera |
| **4** | Tracking | Lab 8 | IoU + `max_missed=15`: **2 ID switches**, 1.05 tracks/seat, 0.75 ms. SORT lost |
| **5** | Attendance decision | Lab 8 | `vote_60`: 4 false attendances vs baseline 8. **All results synthetic** |
| **6** | Jetson & integration | Lab 8 (9-10 blocked) | Whole system **2.7 FPS on a laptop**. **No Jetson measurements exist** |

Every module runs end to end on the real recording, honours the frozen V1 contract, and
passes the automated integration check (**9/9**).

## 2. The one-command demonstration

```bash
python run_all_gate_tests.py                      # 7/7, every module + pipeline on mock data
python3 embedded_sg6/check_integration.py         # 9/9 integration checks
python integration/run_pipeline.py \
    --video "Class Dataset/CR # 29 - Tuesday 6 Oct 2026 - 1155 to 1305.mp4" \
    --detector yunet --score 0.5 --start 1200 --every 25 --max_frames 30 \
    --recognizer sface --gallery module_sg3/week5_sface/galleries/verified.json \
    --sg2_config module_sg1/weekly_work/lab8_integration_gate/sg2_relaxed.json
```

## 3. Suggested running order for the demo (35 minutes)

| Slot | Who | Minutes | Content |
|---|---|---|---|
| Opening | Lead | 2 | The pipeline diagram; what the system must never do (mark a stranger present) |
| SG-1 | Abbas / Hamayun | 8 | `module_sg1/WEEK8_MIDTERM.md` |
| SG-2 | Ibraheem / Haleema | 6 | `module_sg2/WEEK8_MIDTERM.md` |
| SG-3 | Mudassar / Taha | 7 | `module_sg3/WEEK8_MIDTERM.md` |
| SG-4 | Shehryar / Hussain | 6 | `module_sg4/WEEK8_MIDTERM.md` |
| SG-5 | Omer / Mahad | 6 | `module_sg5/WEEK8_MIDTERM.md` |
| SG-6 | Rizwan / Ghulam | 4 | `embedded_sg6/WEEK8_MIDTERM.md` |
| Close | Lead | 2 | The three honest gaps (section 5) and what each costs |

Each pair's file has its own timed script and a "be ready to explain" list. **Stage 1
questions individual members**, so both members of each pair must be able to answer for
every decision in their module.

## 4. Evidence for component B — GitHub and project management (10 marks)

| Asked for | Where it is |
|---|---|
| Repository with sub-group folders | `module_sg1` … `module_sg5`, `embedded_sg6` |
| Branches and reviewed merges | feature branches, PR #1 merged, Week 8 PR open |
| Module READMEs with run instructions | one per module, all commands reproducible from a clean clone |
| Per-lab deliverables | `module_sgN/weekly_work/labX_*/README.md` |
| Automated checks | `.github/workflows/`, `embedded_sg6/check_integration.py` (9/9) |
| Status and blockers | `documentation/status_board.md`, `embedded_sg6/INTEGRATION_STATUS.md` |
| Issue log with owners | `embedded_sg6/INTEGRATION_ISSUES.md` — 10 issues, 8 closed |
| Report template for every pair | `documentation/weekly_report_template.md` |
| Dataset procedure and consent rules | `datasets/README.md` |

**Still missing, and it is cheap to fix:** a populated GitHub Project board
(`documentation/week5_project_board_import.csv` is ready to import) and minutes of one
coordination meeting (`documentation/team_meeting_agenda.md` has the agenda, the minutes
section is empty). Both are explicitly listed in the rubric.

## 5. The three honest gaps — say these before the examiner finds them

### 5a. No Jetson measurements exist (component C, 5 marks)
The board has not been booted. Every timing in this project is a laptop CPU. This also
blocks Labs 9-14 for all six sub-groups. **One command on a booted board**
(`python3 embedded_sg6/jetson_benchmark.py --workload synthetic`) ends it.

### 5b. Enrolment photographs do not transfer to our camera
SG-3 measured classroom crops scoring **0.237** against the enrolment gallery, while two
*different* people score **0.240** and the same person photographed twice scores
**0.68-0.86**. Not one of 139 real crops reached the acceptance threshold.

Until enrolment is captured through the classroom camera, or the camera is moved, **no
end-to-end attendance number this project produces can be valid**, however good detection
and tracking are. It is the single most important thing to fix, and it costs one lecture
of recording.

### 5c. No ground truth for attendance
`roster.csv` has no registration numbers and no consent recorded, and no lecture has a
manual roll call. So the 40-mark integrated-system metric — attendance accuracy against a
roll call — currently has no evidence at all. One person, one lecture.

## 6. What is measured honestly, and what is not

| Claim | Status |
|---|---|
| SG-1 detection accuracy | **Real**, 83 hand-checked faces, ground truth detector-seeded (stated) |
| SG-2 alignment quality | **Real**, 154 variants of 11 real faces; damage synthetic |
| SG-2 accept rates | **Real**, 314 real classroom faces |
| SG-3 recognition | **Real**, 7 verified students + 9 strangers; probes are rescaled portraits |
| SG-3 domain gap | **Real**, 139 real classroom crops |
| SG-4 tracking | **Real** detections; reference is seat position, not hand-labelled tracks |
| SG-5 attendance decisions | **Synthetic only** |
| Any Jetson number | **Does not exist** |
| End-to-end attendance accuracy | **Does not exist** — no roll call, no working recognition on this camera |

## 7. Immediate actions, in order of marks at risk

| # | Action | Owner | Cost |
|---|---|---|---|
| 1 | Boot the Jetson, record one benchmark row and the environment table | SG-6 | an afternoon |
| 2 | Fill `roster.csv` — registration number + written consent per photo | all / lead | one meeting |
| 3 | Re-enrol 3-5 crops per student **through the classroom camera** | SG-3 + SG-6 | one lecture |
| 4 | Manual roll call for one recorded lecture | any one member | one lecture |
| 5 | Populate the GitHub Project board from the prepared CSV | lead | 15 minutes |
| 6 | Hold and minute one coordination meeting | lead | 30 minutes |
| 7 | Settle integration issue 6 (SG-2 field names vs frozen contract) | SG-1 + SG-2 + SG-3 | one discussion |
