# SG-2 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r module_sg2/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
python3 module_sg2/test_sg2_interface.py
```

```bash
python3 module_sg2/get_test_faces.py --enrollment
```

```bash
python3 module_sg2/run_experiment.py --images test_data
```

```bash
python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4
```

The first command is the interface gate test and needs no model. The others build the test set from our own enrolment photos and reproduce the five-config comparison and the threshold sweep.

## 4. Or run everything at once

```bash
./module_sg2/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `module_sg2/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
