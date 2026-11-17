# SG-6 - how to run

All commands are run **from the repository root** unless they say otherwise.

## 1. Install packages

```bash
python3 -m pip install -r embedded_sg6/midterm/code/requirements.txt
```

## 2. Models (if this module needs them)

Models are not committed - they are large and have their own licences. The download
commands are in the module's own `README.md`; `datasets/tools/` and
`module_sg3/week5_sface/scripts/download_models.py` fetch and verify them.

## 3. Run

```bash
python3 run_all_gate_tests.py
```

```bash
python3 embedded_sg6/check_integration.py
```

```bash
python3 embedded_sg6/jetson_benchmark.py \
    --model module_sg1/models/face_detection_yunet_2023mar.onnx \
    --width 2560 --height 1440 --frames 100 --warmup 20
```

```bash
python3 integration/live_demo.py --camera 0 \
    --gallery module_sg3/week5_sface/galleries/class.json
```

On the Jetson, activate the project environment first: `source ~/venv-g2a1/bin/activate`. The system OpenCV 4.6 is too old for the YuNet model and will fail.

## 4. Or run everything at once

```bash
./embedded_sg6/midterm/code/run.sh
```

## Note on the source code

The code is **not duplicated into this folder**. It lives in `embedded_sg6/` where it is
version controlled, tested by CI and imported by the pipeline; a copy here would drift
from it within a week and a grader would have no way to tell which was real. `run.sh`
calls the real thing, so what is demonstrated is what is committed.
