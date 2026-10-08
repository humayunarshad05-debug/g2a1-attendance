# SG6 — Embedded Deployment & System Integration

SG6 keeps one shared, reproducible environment (PC + Jetson), checks that every
subgroup's module still works after merging, and measures performance on the
Jetson.

## Files

| File | Purpose |
|---|---|
| `JETSON_SETUP.md` | Step-by-step reproducible Jetson setup + recorded versions |
| `INTEGRATION_WORKFLOW.md` | Branches, pull-request rules, frozen interfaces, mock inputs |
| `jetson_benchmark.py` | CPU vs GPU benchmark: latency, FPS, memory |
| `check_integration.py` | Runs every module's tests, writes `INTEGRATION_STATUS_AUTO.md` |
| `INTEGRATION_STATUS.md` | Weekly integration status of all subgroups |
| `INTEGRATION_ISSUES.md` | Log of every integration problem and its fix |
| `requirements.txt` | SG6 tool dependencies |
| `env_lock_jetson.txt` | Exact package versions on the Jetson (created during setup) |
| `results/` | Benchmark CSV/Markdown + system info JSON |
| `../.github/workflows/integration-check.yml` | Runs `check_integration.py` on every pull request |

## Quick start

```bash
python3 embedded_sg6/check_integration.py                 # are all modules OK?
python3 embedded_sg6/jetson_benchmark.py --model module_sg2/models/face_detection_yunet_2023mar.onnx
python3 embedded_sg6/jetson_benchmark.py --workload synthetic   # self-test, any machine
```
