"""
SG-5  Session log  -  not just "was this student present", but WHEN.

`attendance.py` answers Present/Absent for the whole lecture. That is what the frozen
V1 contract asks for, and it is not enough to answer the questions a lecturer actually
has: who walked in late, who left at half time, who was in the room for ten minutes and
disappeared.

This keeps, per student, the list of INTERVALS they were visible for:

    Hamayun Arshad   Present   arrived 04:12, left 61:40, 2 spells, 54.3 min of 70.1

INPUT  : SG-4 track outputs, frame by frame (same as attendance.py)
OUTPUT : one record per enrolled student with
         first_seen, last_seen, intervals [[start, end], ...], total_seconds,
         spells (how many separate times they appear), longest_absence, coverage
         (share of the session they were visible for), status

How an interval is decided
--------------------------
A student counts as visible at time t when a track carrying their ID has
identity_confidence >= min_identity_conf. That defaults to 0 on purpose: SG-3 already
returns UNKNOWN for anything below the threshold in its own config, so a second gate
here only hides matches SG-3 accepted, and makes the two modules disagree about what
"recognised" means. Recognition is not continuous - faces turn
away, SG-2 rejects frames, and the live demo only recognises each track every couple of
seconds - so a gap does NOT mean someone left. An interval stays open while the gaps
inside it are shorter than `gap_tolerance_s` (default 30 s) and is closed when a gap
exceeds it. Intervals shorter than `min_spell_s` are dropped as noise rather than
reported as someone appearing for half a second.

Those two numbers are the module's honest knobs: too small and a student who looks down
appears to leave and come back ten times; too large and a student who really did leave
for five minutes is recorded as present throughout. They need calibrating against a
manual roll call, which the project does not have yet.

    python module_sg5/session_log.py      # self-test on a made-up session
"""
import csv
import json

UNKNOWN = "UNKNOWN"


def hhmmss(seconds):
    if seconds is None:
        return "--:--"
    seconds = max(0.0, float(seconds))
    return f"{int(seconds // 60):02d}:{int(seconds % 60):02d}"


class SessionLog:
    def __init__(self, roster, min_identity_conf=0.0, gap_tolerance_s=30.0,
                 min_spell_s=2.0, session_start=0.0):
        self.roster = list(roster)
        self.min_identity_conf = min_identity_conf
        self.gap_tolerance_s = gap_tolerance_s
        self.min_spell_s = min_spell_s
        self.session_start = session_start
        self.now = session_start
        # per student: closed intervals + the one currently open
        self._spells = {s: [] for s in self.roster}
        self._open = {s: None for s in self.roster}          # [start, last_seen]
        self._sightings = {s: 0 for s in self.roster}
        self.unknown_tracks = set()

    # ------------------------------------------------------------------ ingest
    def update(self, tracks, timestamp=None):
        """Call once per analysed frame with SG-4's output."""
        if timestamp is not None:
            self.now = max(self.now, float(timestamp))
        seen = set()
        for t in tracks:
            sid = t.get("student_id")
            if sid is None or sid == UNKNOWN or sid not in self._open:
                if t.get("track_id") is not None:
                    self.unknown_tracks.add(t["track_id"])
                continue
            if float(t.get("identity_confidence", 0.0)) < self.min_identity_conf:
                continue
            seen.add(sid)
            self._sightings[sid] += 1

        for sid in seen:
            spell = self._open[sid]
            if spell is None:
                self._open[sid] = [self.now, self.now]
            elif self.now - spell[1] > self.gap_tolerance_s:
                self._close(sid)                       # gap too long: that spell ended
                self._open[sid] = [self.now, self.now]
            else:
                spell[1] = self.now

        # someone not seen this frame may simply have looked away; only close them
        # once the gap passes the tolerance
        for sid, spell in self._open.items():
            if spell is not None and sid not in seen and self.now - spell[1] > self.gap_tolerance_s:
                self._close(sid)

    def _close(self, sid):
        spell = self._open[sid]
        if spell is None:
            return
        if spell[1] - spell[0] >= self.min_spell_s:
            self._spells[sid].append([round(spell[0], 2), round(spell[1], 2)])
        self._open[sid] = None

    # ------------------------------------------------------------------ output
    def records(self, end_time=None):
        """Current state. Safe to call every frame - it does not mutate anything."""
        end = float(end_time) if end_time is not None else self.now
        out = []
        for sid in self.roster:
            spells = list(self._spells[sid])
            live = self._open[sid]
            if live is not None and live[1] - live[0] >= self.min_spell_s:
                spells = spells + [[round(live[0], 2), round(live[1], 2)]]
            total = sum(b - a for a, b in spells)
            gaps = [spells[i + 1][0] - spells[i][1] for i in range(len(spells) - 1)]
            duration = max(1e-9, end - self.session_start)
            out.append({
                "student_id": sid,
                "status": "Present" if spells else "Absent",
                "still_in_room": live is not None,
                "first_seen": spells[0][0] if spells else None,
                "last_seen": spells[-1][1] if spells else None,
                "arrived": hhmmss(spells[0][0]) if spells else "--:--",
                "left": ("still in room" if live is not None else hhmmss(spells[-1][1]))
                        if spells else "--:--",
                "spells": len(spells),
                "intervals": spells,
                "total_seconds": round(total, 1),
                "total_minutes": round(total / 60.0, 1),
                "coverage": round(total / duration, 3),
                "longest_absence_s": round(max(gaps), 1) if gaps else 0.0,
                "sightings": self._sightings[sid],
            })
        return out

    def finalize(self, end_time=None):
        """Close every open spell and return the final records."""
        if end_time is not None:
            self.now = max(self.now, float(end_time))
        for sid in list(self._open):
            self._close(sid)
        return self.records(end_time)

    def occupancy(self, bucket_s=60.0, end_time=None):
        """How many enrolled students were visible in each bucket - the room over time."""
        end = float(end_time) if end_time is not None else self.now
        recs = self.records(end)
        buckets = []
        t = self.session_start
        while t < end:
            n = sum(any(a <= t + bucket_s and b >= t for a, b in r["intervals"]) for r in recs)
            buckets.append({"from": round(t, 1), "to": round(min(t + bucket_s, end), 1),
                            "label": hhmmss(t), "present": n})
            t += bucket_s
        return buckets

    # ------------------------------------------------------------------ exports
    def write(self, directory, end_time=None, basename="session", reliability=None):
        import os
        os.makedirs(directory, exist_ok=True)
        recs = self.records(end_time)
        end = float(end_time) if end_time is not None else self.now

        with open(os.path.join(directory, basename + ".json"), "w") as fh:
            json.dump({"session_start": self.session_start, "session_end": round(end, 2),
                       "duration_s": round(end - self.session_start, 2),
                       "settings": {"min_identity_conf": self.min_identity_conf,
                                    "gap_tolerance_s": self.gap_tolerance_s,
                                    "min_spell_s": self.min_spell_s},
                       "unknown_tracks": len(self.unknown_tracks),
                       "reliability": reliability,
                       "students": recs,
                       "occupancy_per_minute": self.occupancy(60.0, end)}, fh, indent=1)

        cols = ["student_id", "status", "arrived", "left", "spells", "total_minutes",
                "coverage", "longest_absence_s", "sightings"]
        with open(os.path.join(directory, basename + ".csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=cols)
            w.writeheader()
            for r in recs:
                w.writerow({c: r[c] for c in cols})

        with open(os.path.join(directory, basename + ".md"), "w") as fh:
            fh.write(f"# Attendance session\n\n")
            fh.write(f"Session {hhmmss(self.session_start)} - {hhmmss(end)} "
                     f"(mm:ss into the recording; {(end - self.session_start) / 60:.1f} min long). "
                     f"A student counts as present while recognised with confidence "
                     f">= {self.min_identity_conf}; a gap longer than "
                     f"{self.gap_tolerance_s:.0f}s ends a spell.\n\n")
            present = [r for r in recs if r["status"] == "Present"]
            fh.write(f"**{len(present)} of {len(recs)} enrolled students were seen.**\n\n")
            if reliability:
                fh.write(f"> **How much to trust these names:** {reliability['verdict']}\n>\n"
                         f"> {reliability['detail']}\n\n")
            fh.write("| Student | Status | Arrived | Left | Spells | Minutes | Coverage |\n")
            fh.write("|---|---|---|---|---|---|---|\n")
            for r in sorted(recs, key=lambda x: (x["status"] != "Present",
                                                 x["first_seen"] if x["first_seen"] is not None else 9e9)):
                fh.write(f"| {r['student_id']} | {r['status']} | {r['arrived']} | {r['left']} | "
                         f"{r['spells']} | {r['total_minutes']} | {r['coverage']:.0%} |\n")
            fh.write("\n## Who was in the room, minute by minute\n\n```\n")
            for b in self.occupancy(60.0, end):
                fh.write(f"{b['label']}  {'#' * b['present']}{'' if b['present'] else '.'} "
                         f"{b['present']}\n")
            fh.write("```\n")
        return recs


# --------------------------------------------------------------------- self-test
if __name__ == "__main__":
    log = SessionLog(["Ali", "Sara", "Omar"], gap_tolerance_s=10.0, min_spell_s=1.0)

    def tr(sid, t, conf=0.9):
        return {"frame_id": int(t), "timestamp": t, "track_id": hash(sid) % 100,
                "box": [0, 0, 10, 10], "student_id": sid, "identity_confidence": conf}

    for t in range(0, 60, 2):                 # Ali: there the whole time
        rows = [tr("Ali", t)]
        if 10 <= t <= 30:                     # Sara: arrives late, leaves early
            rows.append(tr("Sara", t))
        if t in (4, 6):                       # Omar: a brief appearance, then gone
            rows.append(tr("Omar", t))
        log.update(rows, t)
    recs = log.finalize(60)
    for r in recs:
        print(f"  {r['student_id']:<6} {r['status']:<8} arrived {r['arrived']} left {r['left']} "
              f"spells={r['spells']} {r['total_minutes']}min coverage={r['coverage']:.0%}")
    assert [r["status"] for r in recs] == ["Present", "Present", "Present"]
    ali, sara, omar = recs
    assert ali["coverage"] > 0.9, ali
    assert 15 <= sara["total_seconds"] <= 25, sara          # ~20 s window
    assert omar["total_seconds"] <= 5, omar
    assert sara["left"] != "still in room"
    print("\nself-test OK")
