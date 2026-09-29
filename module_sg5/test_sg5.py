"""LAB 3 GATE TEST - SG-5.  Run: python module_sg5/test_sg5.py
Mock SG-4 tracks -> SG-5 -> attendance must pass the frozen interface."""
import json, os, sys
from itertools import groupby
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "interfaces"))
from attendance import AttendanceDecider
import validate as V

MOCK = os.path.join(ROOT, "interfaces", "mock")
enrolled = json.load(open(os.path.join(MOCK, "scene_info.json")))["enrolled"]
expected = json.load(open(os.path.join(MOCK, "expected_attendance.json")))
dec = AttendanceDecider(enrolled)
tracks = json.load(open(os.path.join(MOCK, "sg4_output.json")))
for _, frame_tracks in groupby(tracks, key=lambda t: t["frame_id"]):
    dec.process(list(frame_tracks))
recs = dec.finalize()
V.validate_sg5(recs, enrolled)
correct = sum(expected[r["student_id"]] == r["status"] for r in recs)
print(f"SG-5 GATE TEST: PASS  (interface OK; {correct}/{len(recs)} attendance decisions correct)")
