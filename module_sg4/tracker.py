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


    def add_identity(self, track_id, student_id, confidence):
        """Record one recognition vote for an existing track, after the fact.

        Normally identity arrives with the detection, but a real-time system cannot
        afford to recognise every face in every frame: SG-3 costs ~7 ms per face and
        there are ~27 faces per frame. The point of tracking (see this module's header)
        is that a face only has to be recognised ONCE per track and the identity then
        rides along. So the live pipeline tracks first - which is what hands out the
        track ids - and feeds votes back in for the few faces it chose to recognise.
        Returns False if the track has already gone."""
        tr = self.tracks.get(track_id)
        if tr is None:
            return False
        tr["votes"].setdefault(student_id, []).append(float(confidence))
        tr["n_obs"] += 1
        return True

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
        self.last_assignment = {}      # detection index -> track id, for evaluation
        for di, d in enumerate(detections):
            tid = assign.get(di)
            if tid is None:
                tid = self.next_id
                self.next_id += 1
                self.tracks[tid] = {"box": d["box"], "last_frame": frame_id, "votes": {}, "n_obs": 0}
            self.last_assignment[di] = tid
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


# ===========================================================================
# Labs 5-6 alternatives.  Same process(frame_id, timestamp, detections) call,
# same output shape, so integration/run_pipeline.py can swap between them and
# eval_sg4.py can score them against each other on identical input.
# ===========================================================================
import numpy as np


class _Kalman:
    """Constant-velocity Kalman filter on a box, as in SORT (Bewley et al., 2016).

    The box is tracked as [cx, cy, area, aspect] rather than [x, y, w, h]: centre
    and size move smoothly when a person leans or the detector wobbles, whereas
    corners jitter. The filter PREDICTS where the box goes next, so a face can be
    matched even when it moved further than the IoU threshold would allow, and a
    track survives a frame or two with no detection at all.
    """

    def __init__(self, box):
        self.x = np.zeros((7, 1))
        self.x[:4, 0] = self._to_z(box)
        self.F = np.eye(7)
        for i in range(3):
            self.F[i, i + 4] = 1.0                       # position += velocity
        self.H = np.zeros((4, 7))
        self.H[:4, :4] = np.eye(4)
        self.P = np.eye(7) * 10.0
        self.P[4:, 4:] *= 1000.0                         # velocity starts very uncertain
        self.Q = np.eye(7) * 0.01
        self.Q[4:, 4:] *= 0.01
        self.R = np.eye(4)
        self.R[2:, 2:] *= 10.0                           # area/aspect measurements are noisier

    @staticmethod
    def _to_z(box):
        x, y, w, h = [float(v) for v in box]
        return np.array([x + w / 2, y + h / 2, w * h, w / h if h > 0 else 1.0])

    @staticmethod
    def _to_box(z):
        cx, cy, s, r = z[:4]
        s, r = max(s, 1.0), max(r, 1e-3)
        w = float(np.sqrt(s * r))
        h = s / w if w > 0 else 1.0
        return [int(round(cx - w / 2)), int(round(cy - h / 2)), int(round(w)), int(round(h))]

    def predict(self):
        self.x = self.F @ self.x
        self.P = self.F @ self.P @ self.F.T + self.Q
        return self._to_box(self.x[:, 0])

    def update(self, box):
        z = self._to_z(box).reshape(4, 1)
        y = z - self.H @ self.x
        S = self.H @ self.P @ self.H.T + self.R
        K = self.P @ self.H.T @ np.linalg.inv(S)
        self.x = self.x + K @ y
        self.P = (np.eye(7) - K @ self.H) @ self.P

    @property
    def box(self):
        return self._to_box(self.x[:, 0])


class SortTracker:
    """SORT: Kalman prediction + Hungarian (globally optimal) assignment.

    Two differences from the IoU baseline, and both matter in a lecture hall:
      * matching is global, not greedy. Greedy locks in the single best pair first
        and can leave two neighbours fighting over one box; the Hungarian algorithm
        minimises total cost over all pairs at once.
      * an unmatched track is PREDICTED forward instead of being dropped, so a face
        that SG-1 misses for a frame or two keeps its identity instead of coming back
        as a new person with no voting history.

    byte_two_stage=True adds the ByteTrack idea: match high-confidence detections
    first, then give leftover tracks a second chance against the LOW-confidence
    detections that would otherwise be thrown away. In our classroom those are the
    back-row faces, which is exactly where tracks break.
    """

    def __init__(self, iou_threshold=0.3, max_missed=5, min_hits=1,
                 byte_two_stage=False, high_score=0.6, low_score=0.1):
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self.min_hits = min_hits
        self.byte_two_stage = byte_two_stage
        self.high_score, self.low_score = high_score, low_score
        self.tracks = {}
        self.next_id = 1

    # ---- identity voting: identical rule to the baseline, so the comparison is fair
    _identity = IoUTracker._identity

    def _associate(self, dets, track_ids, predicted):
        """Hungarian assignment on 1 - IoU. Returns {detection index: track id}."""
        from scipy.optimize import linear_sum_assignment
        if not dets or not track_ids:
            return {}
        cost = np.ones((len(dets), len(track_ids)))
        for i, d in enumerate(dets):
            for j, tid in enumerate(track_ids):
                cost[i, j] = 1.0 - iou(d["box"], predicted[tid])
        rows, cols = linear_sum_assignment(cost)
        return {int(r): track_ids[int(c)] for r, c in zip(rows, cols)
                if 1.0 - cost[r, c] >= self.iou_threshold}


    def add_identity(self, track_id, student_id, confidence):
        """Record one recognition vote for an existing track, after the fact.

        Normally identity arrives with the detection, but a real-time system cannot
        afford to recognise every face in every frame: SG-3 costs ~7 ms per face and
        there are ~27 faces per frame. The point of tracking (see this module's header)
        is that a face only has to be recognised ONCE per track and the identity then
        rides along. So the live pipeline tracks first - which is what hands out the
        track ids - and feeds votes back in for the few faces it chose to recognise.
        Returns False if the track has already gone."""
        tr = self.tracks.get(track_id)
        if tr is None:
            return False
        tr["votes"].setdefault(student_id, []).append(float(confidence))
        tr["n_obs"] += 1
        return True

    def process(self, frame_id, timestamp, detections):
        predicted = {tid: tr["kf"].predict() for tid, tr in self.tracks.items()}

        if self.byte_two_stage:
            hi_idx = [i for i, d in enumerate(detections) if d.get("confidence", 1.0) >= self.high_score]
            lo_idx = [i for i, d in enumerate(detections)
                      if self.low_score <= d.get("confidence", 1.0) < self.high_score]
            hi = [detections[i] for i in hi_idx]
            lo = [detections[i] for i in lo_idx]
            assign_hi = self._associate(hi, list(self.tracks), predicted)
            taken = set(assign_hi.values())
            left = [t for t in self.tracks if t not in taken]
            assign_lo = self._associate(lo, left, predicted)
            ordered = hi + lo
            origin = hi_idx + lo_idx            # position in `ordered` -> original index
            assign = dict(assign_hi)
            assign.update({len(hi) + k: v for k, v in assign_lo.items()})
        else:
            ordered = list(detections)
            origin = list(range(len(detections)))
            assign = self._associate(ordered, list(self.tracks), predicted)

        self.last_assignment = {}      # detection index -> track id, for evaluation
        for di, d in enumerate(ordered):
            tid = assign.get(di)
            if tid is None:
                tid = self.next_id
                self.next_id += 1
                self.tracks[tid] = {"kf": _Kalman(d["box"]), "last_frame": frame_id,
                                    "votes": {}, "n_obs": 0, "hits": 0}
            tr = self.tracks[tid]
            self.last_assignment[origin[di]] = tid
            tr["kf"].update(d["box"])
            tr["last_frame"] = frame_id
            tr["hits"] += 1
            if d.get("student_id") is not None:
                tr["votes"].setdefault(d["student_id"], []).append(float(d.get("confidence", 0.0)))
                tr["n_obs"] += 1

        for tid in [t for t, tr in self.tracks.items() if frame_id - tr["last_frame"] > self.max_missed]:
            del self.tracks[tid]

        out = []
        for tid, tr in self.tracks.items():
            if tr["last_frame"] != frame_id or tr["hits"] < self.min_hits:
                continue
            sid, conf = self._identity(tr)
            out.append({"frame_id": frame_id, "timestamp": timestamp, "track_id": tid,
                        "box": tr["kf"].box, "student_id": sid, "identity_confidence": conf})
        return out
