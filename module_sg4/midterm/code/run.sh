#!/usr/bin/env bash
# SG-4 - Multi-Person Tracking & Identity Association
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-4 Multi-Person Tracking & Identity Association ==="
echo "repo: $(pwd)"
echo

echo "--- python3 module_sg4/test_sg4.py ..."
(
python3 module_sg4/test_sg4.py
)

echo "--- python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \ ..."
(
python3 module_sg4/eval_sg4.py --video integration/myclassdata.mp4 \
    --start 1200 --frames 60 --stride 5
)

echo
echo "=== SG-4 done ==="
