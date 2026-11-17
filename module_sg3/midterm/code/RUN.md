# SG-3 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r module_sg3/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
cd module_sg3/week5_sface && python3 -m unittest discover -s tests -v
```

```bash
python3 datasets/tools/build_named_gallery.py
```

```bash
python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180
```

```bash
cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py
```

The unit tests need no model or data. The gallery builders need the photos or the recording; the open-set experiment reproduces the threshold choice.

## 4. Or run everything at once

```bash
./module_sg3/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `module_sg3/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
