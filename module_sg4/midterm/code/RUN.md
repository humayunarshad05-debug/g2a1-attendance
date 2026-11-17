# SG-4 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r module_sg4/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
python3 module_sg4/test_sg4.py
```

```bash
python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \
    --start 1200 --frames 60 --stride 5
```

The gate test needs no data. The evaluation runs SG-1 over real video and scores six tracker configurations against a seat-position reference.

## 4. Or run everything at once

```bash
./module_sg4/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `module_sg4/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
