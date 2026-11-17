#!/usr/bin/env bash
# SG-5 - Attendance Decision & Validation
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-5 Attendance Decision & Validation ==="
echo "repo: $(pwd)"
echo

echo "--- cd module_sg5 && python3 -m sg5_attendance generate --output data ..."
(
cd module_sg5 && python3 -m sg5_attendance generate --output data
)

echo "--- cd module_sg5 && python3 -m sg5_attendance evaluate ..."
(
cd module_sg5 && python3 -m sg5_attendance evaluate
)

echo "--- cd module_sg5 && python3 -m unittest discover -s tests -v ..."
(
cd module_sg5 && python3 -m unittest discover -s tests -v
)

echo "--- python3 module_sg5/session_log.py ..."
(
python3 module_sg5/session_log.py
)

echo
echo "=== SG-5 done ==="
