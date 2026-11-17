#!/usr/bin/env bash
# SG-6 - Embedded Deployment & System Integration
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-6 Embedded Deployment & System Integration ==="
echo "repo: $(pwd)"
echo

echo "--- python3 run_all_gate_tests.py ..."
(
python3 run_all_gate_tests.py
)

echo "--- python3 embedded_sg6/check_integration.py ..."
(
python3 embedded_sg6/check_integration.py
)

echo "--- python3 embedded_sg6/jetson_benchmark.py \ ..."
(
python3 embedded_sg6/jetson_benchmark.py \
    --model module_sg1/models/face_detection_yunet_2023mar.onnx \
    --width 2560 --height 1440 --frames 100 --warmup 20
)

echo "--- python3 integration/live_demo.py --camera 0 \ ..."
(
python3 integration/live_demo.py --camera 0 \
    --gallery module_sg3/week5_sface/galleries/class.json
)

echo
echo "=== SG-6 done ==="
