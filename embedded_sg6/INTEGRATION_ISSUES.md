# Integration issue log

Every problem found while combining modules or running on the Jetson goes
here. Also open a GitHub issue (label `integration`) and put its number in the
"Issue" column.

| # | Date | Module | Problem | Effect | Fix / status | Issue |
|---|---|---|---|---|---|---|
| 1 | 2026-10-08 | SG2 | File uploaded as `sg2_quality_align.py.py` (double extension) | `import sg2_quality_align` fails, so demo and tests break | Rename to `sg2_quality_align.py` — open | # |
| 2 | 2026-10-08 | SG2 | `configs/` folder uploaded as a single file named `config` | Selected config (`configs/selected.json`) cannot be loaded | Re-upload folder with 6 JSON files — open | # |
| 3 | 2026-10-08 | SG2 | `run_experiment`, `download_models` uploaded without `.py` | Scripts cannot be run or imported | Rename — open | # |
| 4 | 2026-10-08 | SG2 | Helper files (`mock_sg1.py`, `get_test_faces.py`, `requirements.txt`) not pushed | Tests that need the SG1 mock cannot run from a fresh clone | Push missing files — open | # |
| 5 | 2026-10-08 | All | YuNet model is large and stored outside the repo | Fresh clone has no model | Use `download_models.py`; model listed in `.gitignore` — closed | # |
| 6 | | | | | | |

**Status values:** open / in progress / closed.
