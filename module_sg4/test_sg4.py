"""LAB 3 GATE TEST - SG-4.  Run: python module_sg4/test_sg4.py
Mock SG-1 boxes + mock SG-3 identities -> SG-4 -> output must pass the frozen interface."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, "interfaces"))
from tracker import IoUTracker
import validate as V

MOCK = os.path.join(ROOT, "interfaces", "mock")
sg1 = json.load(open(os.path.join(MOCK, "sg1_output.json")))
ids = {(d["frame_id"], d["face_id"]): d for d in json.load(open(os.path.join(MOCK, "sg3_output.json")))}
gt = json.load(open(os.path.join(MOCK, "ground_truth.json")))
trk = IoUTracker()
track_of = {}   # true person -> set of track ids given to them (1 = perfect, >1 = ID switch)
for fr, g in zip(sg1, gt):
    dets = []
    for f in fr["faces"]:
        r = ids.get((fr["frame_id"], f["face_id"]))
        dets.append({"face_id": f["face_id"], "box": f["box"],
                     "student_id": r["student_id"] if r else None, "confidence": r["confidence"] if r else 0.0})
    out = trk.process(fr["frame_id"], fr["timestamp"], dets)
    V.validate_sg4(out)
    for t in out:
        for p in g["people"]:
            if p["box"] == t["box"]:
                track_of.setdefault(p["pid"], set()).add(t["track_id"])
switches = sum(len(v) - 1 for v in track_of.values())
print(f"SG-4 GATE TEST: PASS  (interface OK; {len(track_of)} people tracked, ID switches = {switches})")
