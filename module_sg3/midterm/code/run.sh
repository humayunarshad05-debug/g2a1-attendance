#!/usr/bin/env bash
# SG-3 - Student Face Recognition
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-3 Student Face Recognition ==="
echo "repo: $(pwd)"
echo

echo "--- cd module_sg3/week5_sface && python3 -m unittest discover -s tests -v ..."
(
cd module_sg3/week5_sface && python3 -m unittest discover -s tests -v
)

echo "--- python3 datasets/tools/build_named_gallery.py ..."
(
python3 datasets/tools/build_named_gallery.py
)

echo "--- python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180 ..."
(
python3 datasets/tools/build_camera_gallery.py --enrol_at 600 --window 180
)

echo "--- cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py ..."
(
cd module_sg3/week5_sface && python3 scripts/experiment_open_set.py
)

echo
echo "=== SG-3 done ==="
