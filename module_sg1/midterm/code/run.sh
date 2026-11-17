#!/usr/bin/env bash
# SG-1 - Classroom Face Detection
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-1 Classroom Face Detection ==="
echo "repo: $(pwd)"
echo

echo "--- python3 module_sg1/test_sg1.py ..."
(
python3 module_sg1/test_sg1.py
)

echo "--- python3 module_sg1/compare_sg1.py --suite lab6 \ ..."
(
python3 module_sg1/compare_sg1.py --suite lab6 \
    --frames datasets/raw/cr29_2026-10-06/frames \
    --gt datasets/raw/cr29_2026-10-06/gt.json --tag cr29
)

echo
echo "=== SG-1 done ==="
