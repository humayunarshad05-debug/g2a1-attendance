# SG6 — Week 5 report section (fill in the blanks with real measurements)

## Task
Verify the common Jetson/Git integration environment, run a representative
upstream module on the Jetson, and compare CPU and GPU execution.

## Environment
The shared environment is documented step by step in
`embedded_sg6/JETSON_SETUP.md`. Board: ______; L4T/JetPack: ______; power mode:
______ with `jetson_clocks` ______; Python ______; OpenCV ______ (CUDA: yes/no).
Exact package versions are versioned in `embedded_sg6/env_lock_jetson.txt`.

## Module on the Jetson
We ran the YuNet face detector used by SG1/SG2 (representative upstream
module) with `embedded_sg6/jetson_benchmark.py` on ______ frames at
640×480 (source: synthetic / LFW images / camera), after 20 warm-up frames.

| Backend | Mean latency (ms) | p95 latency (ms) | FPS | Process RAM (MB) | System RAM peak (MB) | GPU util (%) |
|---|---|---|---|---|---|---|
| CPU | | | | | | |
| CUDA (FP32) | | | | | | |
| CUDA (FP16) | | | | | | |

Observations: ______ (e.g. speed-up of GPU over CPU, whether FP16 helps,
whether p95 is close to the mean = stable timing, memory headroom).
If OpenCV on the Jetson has no CUDA support, state that the GPU rows were
skipped and log it as an integration issue.

## Integration status
All subgroup modules were checked with `embedded_sg6/check_integration.py` on
branch `integration` at commit ______ (table: `INTEGRATION_STATUS.md` and
`INTEGRATION_STATUS_AUTO.md`). Every pull request into `integration` runs the
same check automatically (GitHub Actions), and `integration`/`main` are
protected so a branch that breaks the agreed interfaces cannot be merged.

## Integration issues
______ issues were logged in `INTEGRATION_ISSUES.md`; ______ are closed.
The main ones were ______.

## System-level note
Detector or recognizer speed alone is not attendance-system performance.
Each downstream subgroup tests with mock upstream inputs (e.g.
`module_sg2/mock_sg1.py`), so no subgroup waits for another to finish.
