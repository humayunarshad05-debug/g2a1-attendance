#!/usr/bin/env bash
# SG-1 - record the demo video and the comparison still for the submission email.
# Both outputs are gitignored: they show identifiable classmates.
set -euo pipefail
cd "$(dirname "$0")/../../.."
OUT="module_sg1/midterm/mail"
VIDEO="${1:-integration/myclassdata.mp4}"

echo "=== 1/2  detector comparison still (Haar vs YuNet vs SCRFD) ==="
python3 module_sg1/make_demo_images.py \
    --frame datasets/raw/cr29_2026-10-06/frames/frame_0003.png \
    --gt datasets/raw/cr29_2026-10-06/gt.json --frame_id 3
cp datasets/raw/cr29_2026-10-06/demo/frame_0003_compare.jpg "$OUT/detector_comparison.jpg"

echo "=== 2/2  demo video: detection running on the lecture ==="
# 960 px and 240 samples keeps the file comfortably under the 25 MB mail limit
# while the boxes stay perfectly readable. Raise --display_width for a sharper
# file if you are sharing by link instead of attaching.
python3 integration/live_demo.py --video "$VIDEO" \
    --start 1200 --every 12 --max_frames 240 \
    --detector yunet --score 0.5 --display_width 960 \
    --no_window --save "$OUT/demo_video.mp4"

echo
echo "wrote $OUT/demo_video.mp4 and $OUT/detector_comparison.jpg"
ls -lh "$OUT"/demo_video.mp4 "$OUT"/detector_comparison.jpg | awk '{print "  "$5"\t"$NF}'
