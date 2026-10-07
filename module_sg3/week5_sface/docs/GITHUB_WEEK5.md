# GitHub and Project board setup

One team repository, stable `main`, shared interfaces/configuration and SG1–SG6 ownership folders. Develop on `sg3/week5-recognition`, review a PR with SG2/SG4/SG6, and merge only after interface and reproduction checks. Preserve the genuine Week 4 baseline with its existing commit/tag; this new package is not evidence of prior work.

Create one GitHub Project from Team Planning/Board template. States: Backlog/To Do → In Progress → Review/Blocked → Done. Fields: primary owner, subgroup, week, type, evidence URL. Labels: `W5`, `SG3`, `Code`, `Research`, `Test`, `Integration`, `Documentation`. Owners and status history must reflect actual work.

| Suggested issue title | Completion evidence |
|---|---|
| W5 · SG3 · Reproduce SFace enrollment and inference | Commands, model hash, run log and gallery metadata |
| W5 · SG3 · Agree SG2/SG4 V1 adapter | Reviewed contract and integration test with both subgroup owners |
| W5 · SG3 · Freeze validation/test splits | Consented data manifest, split counts, no overlap |
| W5 · SG3 · Compare UNKNOWN thresholds | Same-set comparison.csv, per-sample errors and selection rationale |
| W5 · SG3 · Evaluate buffalo_s reference | Verified model source/terms, separate gallery, real model comparison or documented blocker |
| W5 · SG3 · Benchmark on Orin Nano | Hardware/software/power settings, latency, wall FPS, tegrastats log |
| W5 · SG3 · Peer reproduce the demo | Second member's run evidence and README fixes |
| W5 · SG3 · Prepare Week 6 decision | Report with failure analysis and frozen preliminary configuration |

Use one primary owner per issue. Link branch/PR/results. Mark Done only after a peer confirms the evidence. Empty SG folders and an unused board do not earn the bonus. No remote issues/board/repository are created by this archive.

Group leader meeting note template: date, attendees, agenda, SG1–SG6 Green/Amber/Red cooperation status, blockers, agreed interface decisions, action/owner/due date, linked issues. Report genuine blockers instead of invented cooperation. The PDF contains inconsistent 70/72 totals; ask the TA how the added coordination bonus is scored rather than silently correcting the authoritative rubric.
