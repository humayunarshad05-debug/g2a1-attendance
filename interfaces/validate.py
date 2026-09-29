"""
validate.py  -  checks that a module's output follows the FROZEN V1 INTERFACE.

Every pair calls the matching function in their test script. If the output has
the wrong shape (missing key, wrong type, confidence outside 0..1, ...),
it raises InterfaceError with a clear message.

This is the "Lab 3 gate" check:  mock input -> module -> CORRECT interface output.
See interfaces/INTERFACES.md for the human-readable contract.
"""
import numpy as np

ALIGNED_SIZE = 112           # SG-2 -> SG-3 face size (pixels)
REJECT_REASONS = {"too_small", "blurry", "too_dark", "too_bright", "turned_away", "invalid_box"}
STATUSES = {"Present", "Absent"}


class InterfaceError(Exception):
    pass


def _need(cond, msg):
    if not cond:
        raise InterfaceError(msg)


def _is_num(v):
    return isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool)


def _check_conf(v, name):
    _need(_is_num(v), f"{name} must be a number, got {type(v).__name__}")
    _need(0.0 <= float(v) <= 1.0, f"{name} must be between 0 and 1, got {v}")


def _check_box(box, name="box"):
    _need(isinstance(box, (list, tuple)) and len(box) == 4, f"{name} must be [x, y, w, h]")
    _need(all(_is_num(v) for v in box), f"{name} values must be numbers")
    _need(box[2] > 0 and box[3] > 0, f"{name} width and height must be > 0, got {box}")


def _check_time(obj):
    _need(isinstance(obj.get("frame_id"), (int, np.integer)), "frame_id must be an integer")
    _need(_is_num(obj.get("timestamp")) and obj["timestamp"] >= 0, "timestamp must be seconds >= 0")


def validate_sg1(out):
    """SG-1 output for ONE frame."""
    _need(isinstance(out, dict), "SG-1 output must be a dict")
    _check_time(out)
    _need(isinstance(out.get("faces"), list), "faces must be a list (use [] when no face is found)")
    ids = set()
    for f in out["faces"]:
        _need(isinstance(f.get("face_id"), (int, np.integer)), "face_id must be an integer")
        _need(f["face_id"] not in ids, "face_id must be unique within a frame")
        ids.add(f["face_id"])
        _check_box(f.get("box"))
        _check_conf(f.get("confidence"), "confidence")
        lm = f.get("landmarks")
        _need(lm is None or (len(lm) == 5 and all(len(p) == 2 for p in lm)),
              "landmarks must be None or 5 points [[x,y] x5]: left eye, right eye, nose, left mouth, right mouth")
    return True


def validate_sg2(out):
    """SG-2 output for ONE face."""
    _need(isinstance(out, dict), "SG-2 output must be a dict")
    _need(isinstance(out.get("face_id"), (int, np.integer)), "face_id must be an integer")
    _need(isinstance(out.get("accepted"), bool), "accepted must be True/False")
    _check_conf(out.get("quality_score"), "quality_score")
    face = out.get("aligned_face")
    if out["accepted"]:
        _need(out.get("reject_reason") is None, "reject_reason must be None when accepted")
        _need(isinstance(face, np.ndarray), "aligned_face must be a numpy image when accepted")
        _need(face.shape == (ALIGNED_SIZE, ALIGNED_SIZE, 3) and face.dtype == np.uint8,
              f"aligned_face must be {ALIGNED_SIZE}x{ALIGNED_SIZE}x3 uint8 (BGR), got {face.shape} {face.dtype}")
    else:
        _need(out.get("reject_reason") in REJECT_REASONS,
              f"reject_reason must be one of {sorted(REJECT_REASONS)}, got {out.get('reject_reason')}")
        _need(face is None, "aligned_face must be None when rejected")
    return True


def validate_sg3(out):
    """SG-3 output for ONE face."""
    _need(isinstance(out, dict), "SG-3 output must be a dict")
    _need(isinstance(out.get("face_id"), (int, np.integer)), "face_id must be an integer")
    _need(isinstance(out.get("student_id"), str) and out["student_id"], "student_id must be a non-empty string or 'UNKNOWN'")
    _check_conf(out.get("confidence"), "confidence")
    return True


def validate_sg4(out_list):
    """SG-4 output for ONE frame: a list of active tracks."""
    _need(isinstance(out_list, list), "SG-4 output must be a list of tracks (use [] when none)")
    ids = set()
    for t in out_list:
        _check_time(t)
        _need(isinstance(t.get("track_id"), (int, np.integer)), "track_id must be an integer")
        _need(t["track_id"] not in ids, "track_id must be unique within a frame")
        ids.add(t["track_id"])
        _check_box(t.get("box"))
        _need(isinstance(t.get("student_id"), str), "student_id must be a string ('UNKNOWN' if not known yet)")
        _check_conf(t.get("identity_confidence"), "identity_confidence")
    return True


def validate_sg5(records, enrolled):
    """SG-5 final output: one record per ENROLLED student."""
    _need(isinstance(records, list), "SG-5 output must be a list")
    got = [r.get("student_id") for r in records]
    _need(sorted(got) == sorted(enrolled), f"SG-5 must return exactly one record per enrolled student, got {got}")
    for r in records:
        _need(r.get("status") in STATUSES, f"status must be one of {STATUSES}")
        _need(isinstance(r.get("confident_frames"), (int, np.integer)), "confident_frames must be an integer")
        _need(isinstance(r.get("evidence_track_ids"), list), "evidence_track_ids must be a list")
        for k in ("first_seen", "last_seen"):
            _need(r.get(k) is None or _is_num(r[k]), f"{k} must be seconds or None")
    return True
