# Integration issue log

Every problem found while combining modules or running on the Jetson goes
here. Also open a GitHub issue (label `integration`) and put its number in the
"Issue" column.

| # | Date | Module | Problem | Effect | Fix / status | Issue |
|---|---|---|---|---|---|---|
| 1 | 2026-10-08 | SG2 | File uploaded as `sg2_quality_align.py.py` (double extension) | `import sg2_quality_align` fails, so demo and tests break | Renamed to `sg2_quality_align.py` (commit 3bca578); imports in `integration/run_pipeline.py` and `run_all_gate_tests.py` updated to match — closed | # |
| 2 | 2026-10-08 | SG2 | `configs/` folder uploaded as a single file named `config` | Selected config (`configs/selected.json`) cannot be loaded | The `config` file turned out to be the 6 JSONs concatenated; split back into `configs/{A..E}*.json` + `selected.json` and the stray file removed — closed. **SG2 to confirm the values match their Week-5 run** | # |
| 3 | 2026-10-08 | SG2 | `run_experiment`, `download_models` uploaded without `.py` | Scripts cannot be run or imported | Rename — open | # |
| 4 | 2026-10-08 | SG2 | Helper files (`interface/`, `mock_sg1.py`, `get_test_faces.py`, `requirements.txt`, `results/`) not pushed | Tests that need the SG1 mock cannot run from a fresh clone | `interface/example_input.json` rebuilt by SG6 so the gate test runs (**SG2 to replace with their original**); `interface/SG2_V1_INTERFACE.md`, `mock_sg1.py`, `get_test_faces.py`, `requirements.txt`, `results/` still missing — in progress | # |
| 5 | 2026-10-08 | All | YuNet model is large and stored outside the repo | Fresh clone has no model | Use `download_models.py`; model listed in `.gitignore` — closed | # |
| 6 | 2026-10-24 | SG2 | SG2's module does not follow the frozen V1 output contract: `bbox`/`normalized_face`/`reject_reasons` (list, 11 values) instead of `box`/`aligned_face`/`reject_reason` (single, 6 values) | `run_pipeline.py` crashed with `KeyError: 'reject_reason'`; `validate_sg2()` rejects the output | SG6 added an adapter (`as_sg2_detection` / `sg2_to_v1` in `integration/run_pipeline.py`) that translates both ways and keeps SG2's full reason list in `quality_details["sg2_reject_reasons"]`. Pipeline passes again. **Team decision still needed:** either SG2 renames its fields to V1, or V1 is amended (new reasons `low_contrast`, `no_landmarks`, `low_detection_confidence`, `extreme_roll`) with a dated change-log entry — in progress | # |
| 7 | | | | | | |

**Status values:** open / in progress / closed.
