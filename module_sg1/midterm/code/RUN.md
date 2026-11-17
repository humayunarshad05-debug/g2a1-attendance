# SG-1 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r module_sg1/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
python3 module_sg1/test_sg1.py
```

```bash
python3 module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29
```

The first command is the interface gate test and needs no data or model. The second reproduces the full comparison table and needs the YuNet model (see `module_sg1/README.md` for the one-line download) and the labelled frames.

## 4. Or run everything at once

```bash
./module_sg1/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `module_sg1/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
