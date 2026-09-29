"""
SG-4  Multi-Person Tracking & Identity Association
INPUT (per frame): list of detections [{"face_id", "box":[x,y,w,h], "student_id" or None, "confidence"}]
                   (box from SG-1; student_id/confidence from SG-3, None if SG-2 rejected the face)
OUTPUT(per frame): list of tracks [{"frame_id","timestamp","track_id","box","student_id","identity_confidence"}]

WHY TRACK?  Recognition on one frame can be wrong. If we know "this box in frame 11
is the SAME person as that box in frame 10", we can COLLECT votes over many frames
and trust the identity much more. It also keeps identity when a face is briefly
blurry (SG-2 rejected it, but the track continues).

BASELINE HERE: IoU tracker (greedy).
  IoU = "Intersection over Union" = how much two boxes overlap (0 = not at all, 1 = same box).
  A new box joins the existing track it overlaps most (if IoU >= iou_threshold).
  Otherwise it starts a NEW track. Tracks not seen for max_missed frames are deleted.
Labs 4-6 alternatives: SORT (adds Kalman-filter motion prediction), ByteTrack, DeepSORT.
"""

UNKNOWN = "UNKNOWN"


def iou(a, b):
    ax0, ay0, aw, ah = a
    bx0, by0, bw, bh = b
    ix = max(0, min(ax0 + aw, bx0 + bw) - max(ax0, bx0))
    iy = max(0, min(ay0 + ah, by0 + bh) - max(ay0, by0))
    inter = ix * iy
    union = aw * ah + bw * bh - inter
    return inter / union if union > 0 else 0.0


class IoUTracker:
    def __init__(self, iou_threshold=0.3, max_missed=5):
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self.tracks = {}      # track_id -> {"box", "last_frame", "votes": {sid: [confs]}, "n_obs"}
        self.next_id = 1

    def _identity(self, tr):
        """Pick the student with the highest TOTAL confidence of votes."""
        if not tr["votes"] or tr["n_obs"] == 0:
            return UNKNOWN, 0.0
        best = max(tr["votes"], key=lambda s: sum(tr["votes"][s]))
        # identity_confidence = average support for 'best' over ALL recognized observations
        conf = sum(tr["votes"][best]) / tr["n_obs"]
        if best == UNKNOWN:
            return UNKNOWN, round(min(1.0, conf), 3)
        return best, round(min(1.0, conf), 3)

    def process(self, frame_id, timestamp, detections):
        # 1. greedy matching: highest-overlap pairs first
        pairs = []
        for di, d in enumerate(detections):
            for tid, tr in self.tracks.items():
                s = iou(d["box"], tr["box"])
                if s >= self.iou_threshold:
                    pairs.append((s, di, tid))
        pairs.sort(reverse=True)
        used_d, used_t, assign = set(), set(), {}
        for s, di, tid in pairs:
            if di in used_d or tid in used_t:
                continue
            used_d.add(di); used_t.add(tid); assign[di] = tid

        # 2. update matched tracks / create new tracks
        for di, d in enumerate(detections):
            tid = assign.get(di)
            if tid is None:
                tid = self.next_id
                self.next_id += 1
                self.tracks[tid] = {"box": d["box"], "last_frame": frame_id, "votes": {}, "n_obs": 0}
            tr = self.tracks[tid]
            tr["box"], tr["last_frame"] = d["box"], frame_id
            if d.get("student_id") is not None:          # only if recognition ran on this face
                tr["votes"].setdefault(d["student_id"], []).append(float(d.get("confidence", 0.0)))
                tr["n_obs"] += 1

        # 3. delete tracks that disappeared for too long
        for tid in [t for t, tr in self.tracks.items() if frame_id - tr["last_frame"] > self.max_missed]:
            del self.tracks[tid]

        # 4. output only tracks seen in THIS frame
        out = []
        for tid, tr in self.tracks.items():
            if tr["last_frame"] != frame_id:
                continue
            sid, conf = self._identity(tr)
            out.append({"frame_id": frame_id, "timestamp": timestamp, "track_id": tid,
                        "box": [int(v) for v in tr["box"]], "student_id": sid,
                        "identity_confidence": conf})
        return out
