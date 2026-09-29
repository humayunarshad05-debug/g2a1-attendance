"""
SG-5  Attendance Decision & Validation
INPUT : SG-4 track outputs, frame by frame, + the list of enrolled students
OUTPUT: one record per enrolled student:
        {"student_id", "status": "Present"/"Absent", "first_seen", "last_seen",
         "confident_frames", "evidence_track_ids"}

KEY IDEA: Recognizing a face ONCE is not enough to mark someone present, because
one frame can be wrong. We only mark Present when there is REPEATED, CONFIDENT
evidence:
   - seen with identity_confidence >= min_identity_conf
   - in at least min_confident_frames frames
   - spread over at least min_duration_s seconds
Otherwise -> Absent. "UNKNOWN" tracks are NEVER marked as any student.

All three numbers are STARTING GUESSES for the 10 fps / 3-second mock video.
For a real lecture (e.g. check over the first 10 minutes), SG-5 must choose and
justify real values in Labs 5-7. That is this pair's key experiment.
"""
UNKNOWN = "UNKNOWN"


class AttendanceDecider:
    def __init__(self, enrolled, min_identity_conf=0.6, min_confident_frames=10, min_duration_s=1.0):
        self.enrolled = list(enrolled)
        self.min_identity_conf = min_identity_conf
        self.min_confident_frames = min_confident_frames
        self.min_duration_s = min_duration_s
        self.evidence = {s: {"frames": set(), "first": None, "last": None, "tracks": set()} for s in self.enrolled}
        self.unknown_tracks = set()

    def process(self, tracks):
        """Call once per frame with SG-4's output."""
        for t in tracks:
            sid = t["student_id"]
            if sid == UNKNOWN or sid not in self.evidence:
                self.unknown_tracks.add(t["track_id"])
                continue
            if t["identity_confidence"] < self.min_identity_conf:
                continue
            ev = self.evidence[sid]
            ev["frames"].add(t["frame_id"])
            ev["tracks"].add(t["track_id"])
            ts = t["timestamp"]
            ev["first"] = ts if ev["first"] is None else min(ev["first"], ts)
            ev["last"] = ts if ev["last"] is None else max(ev["last"], ts)

    def finalize(self):
        records = []
        for sid in self.enrolled:
            ev = self.evidence[sid]
            n = len(ev["frames"])
            dur = 0.0 if ev["first"] is None else ev["last"] - ev["first"]
            present = n >= self.min_confident_frames and dur >= self.min_duration_s
            records.append({"student_id": sid, "status": "Present" if present else "Absent",
                            "first_seen": ev["first"], "last_seen": ev["last"],
                            "confident_frames": n, "evidence_track_ids": sorted(ev["tracks"])})
        return records
