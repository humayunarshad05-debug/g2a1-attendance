#!/usr/bin/env bash
# SG-2 - Face Quality, Alignment & Preprocessing
# Runs this sub-group's checks in order, from the repository root.
set -euo pipefail
cd "$(dirname "$0")/../../.."
echo "=== SG-2 Face Quality, Alignment & Preprocessing ==="
echo "repo: $(pwd)"
echo

echo "--- python3 module_sg2/test_sg2_interface.py ..."
(
python3 module_sg2/test_sg2_interface.py
)

echo "--- python3 module_sg2/get_test_faces.py --enrollment ..."
(
python3 module_sg2/get_test_faces.py --enrollment
)

echo "--- python3 module_sg2/run_experiment.py --images test_data ..."
(
python3 module_sg2/run_experiment.py --images test_data
)

echo "--- python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4 ..."
(
python3 module_sg2/sweep_classroom.py --video integration/myclassdata.mp4
)

echo
echo "=== SG-2 done ==="
