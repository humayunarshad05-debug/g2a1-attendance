# Integration status (generated - do not edit by hand)

`python3 embedded_sg6/check_integration.py` on 2026-10-24 14:05, Python 3.9.6.

| Sub-group | Check | Result | Note | Seconds |
|---|---|---|---|---|
| team | mock data can be regenerated | PASS | Mock data written to /Users/hamayunarshad/Documents/cv/g2a1-attendance/interfaces/mock  (3 | 0.2 |
| SG-1 | detection output obeys the frozen V1 contract | PASS | SG-1 YuNet parser test: PASS  (landmark order, clipping, None -> []) | 0.3 |
| SG-2 | quality/alignment output obeys its V1 contract | PASS | ALL PASS | 0.3 |
| SG-3 | recognition output obeys the frozen V1 contract | PASS | SG-3 GATE TEST: PASS  (interface OK; 77/77 identities match mock labels, incl. UNKNOWN vis | 0.1 |
| SG-3 | SFace package's own unit tests | PASS | OK | 0.2 |
| SG-4 | tracking output obeys the frozen V1 contract | PASS | SG-4 GATE TEST: PASS  (interface OK; 5 people tracked, ID switches = 0) | 0.1 |
| SG-5 | attendance output obeys the frozen V1 contract | PASS | SG-5 GATE TEST: PASS  (interface OK; 4/4 attendance decisions correct) | 0.1 |
| SG-5 | attendance engine's own unit tests | PASS | OK | 0.3 |
| SG-6 | whole pipeline on mock data, 4/4 attendance | PASS | Saved integration/output/attendance.json | 0.3 |

**9 passed, 0 failed, 0 skipped.**

SKIP means the check needs something kept out of git on purpose - a model file, the recording, or student photos. A fresh clone is expected to skip those and still pass.
