# Repository integration status (all subgroups)

Updated by SG6 each week. The automatic part (test results) is produced by
`python3 embedded_sg6/check_integration.py` → `INTEGRATION_STATUS_AUTO.md`.

| Subgroup | Folder | Branch merged into `integration` | Tests pass (PC) | Tests pass (Jetson) | Uses mock upstream input | Interface file in `interfaces/` | Notes |
|---|---|---|---|---|---|---|---|
| SG1 | `module_sg1` | | | | n/a (first stage) | | |
| SG2 | `module_sg2` | | | | yes (`mock_sg1.py`) | | see issues 1–4 |
| SG3 | (folder?) | PR #1 merged (SFace Week 5) | | | | | |
| SG4 | | | | | | | |
| SG5 | | | | | | | |
| SG6 | `embedded_sg6` | | | | n/a | n/a | |

Fill each cell with ✅, ❌ or a short note. Date of last update: ______
