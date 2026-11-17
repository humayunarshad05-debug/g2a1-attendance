# SG-5 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r module_sg5/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
cd module_sg5 && python3 -m sg5_attendance generate --output data
```

```bash
cd module_sg5 && python3 -m sg5_attendance evaluate
```

```bash
cd module_sg5 && python3 -m unittest discover -s tests -v
```

```bash
python3 module_sg5/session_log.py
```

**No packages to install** - SG-5 uses the Python standard library only. `generate` recreates the 120 labelled sessions from fixed seeds (hash verified), `evaluate` compares all nine rule configurations, and `session_log.py` self-tests the arrival/departure logic.

## 4. Or run everything at once

```bash
./module_sg5/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `module_sg5/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
