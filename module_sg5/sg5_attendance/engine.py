"""Convert fresh, time-spaced identity evidence into auditable attendance records."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Streaming decisions (line 49); Explicit session finalization (line 161).

from collections import Counter, deque
from copy import deepcopy
from statistics import mean
from typing import Any, Iterable

from .models import InputError, Observation, RuleConfig, finite_number, identifier


class AttendanceEngine:
    """One instance per session; update from an ordered, single-threaded stream."""

    def __init__(self, session_id: str, roster: Iterable[str], config: RuleConfig):
        self.session_id = identifier(session_id, "session_id")
        if isinstance(roster, (str, bytes)):
            raise InputError("roster must be a sequence of student IDs")
        self.roster = tuple(roster)
        if not self.roster or len(self.roster) > 4096:
            raise InputError("roster must contain between 1 and 4096 student IDs")
        for student in self.roster:
            identifier(student, "roster student_id")
            if student == "UNKNOWN":
                raise InputError("UNKNOWN is reserved and cannot appear in the roster")
        if len(set(self.roster)) != len(self.roster):
            raise InputError("roster contains duplicate student IDs")
        if not isinstance(config, RuleConfig):
            raise InputError("config must be a validated RuleConfig")
        self.config = config
        self._roster_set = set(self.roster)
        self._tracks: dict[str, deque[Observation]] = {}
        self._last_track_sample: dict[str, float] = {}
        self._seen: dict[str, tuple[Any, ...]] = {}
        self._confirmed: dict[str, dict[str, Any]] = {}
        self._last_time = 0.0
        self._closed_at: float | None = None
        self.statistics: Counter[str] = Counter()

    def _expire_tracks(self, now: float) -> None:
        cutoff = now - self.config.evidence_window_seconds
        for track, history in list(self._tracks.items()):
            while history and history[0].timestamp_seconds < cutoff:
                history.popleft()
            if not history:
                del self._tracks[track]
                self._last_track_sample.pop(track, None)

    def update(self, observation: Observation) -> dict[str, Any] | None:
        """Return a new PRESENT record once, or None when evidence is insufficient."""
        if self._closed_at is not None:
            raise InputError("Cannot update a closed session; create a new engine")
        if not isinstance(observation, Observation):
            raise InputError("update requires a validated Observation")
        if observation.session_id != self.session_id:
            raise InputError("Observation belongs to a different session")
        if observation.timestamp_seconds < self._last_time:
            raise InputError("Observations must be ordered by nondecreasing timestamp_seconds")
        signature = (observation.track_id, observation.student_id, observation.confidence, observation.quality_valid)
        if observation.is_fresh and observation.observation_id in self._seen:
            if self._seen[observation.observation_id] != signature:
                raise InputError("An observation_id was reused for conflicting evidence")
            self._last_time = observation.timestamp_seconds
            self._expire_tracks(self._last_time)
            self.statistics["duplicates_ignored"] += 1
            return None
        if observation.is_fresh and len(self._seen) >= self.config.maximum_observation_ids:
            raise InputError("Session observation-ID capacity reached; close or shorten the session")
        self._last_time = observation.timestamp_seconds
        self._expire_tracks(self._last_time)
        self.statistics["observations_received"] += 1
        if not observation.is_fresh:
            self.statistics["cached_ignored"] += 1
            return None
        self._seen[observation.observation_id] = signature
        if not observation.quality_valid:
            self.statistics["quality_rejected"] += 1
            return None
        student = observation.student_id
        if student != "UNKNOWN" and student not in self._roster_set:
            self.statistics["unenrolled_rejected"] += 1
            return None
        track = observation.track_id
        previous_sample = self._last_track_sample.get(track)
        if previous_sample is not None and observation.timestamp_seconds - previous_sample < self.config.minimum_sample_interval_seconds - 1e-9:
            self.statistics["oversampling_ignored"] += 1
            return None
        if track not in self._tracks and len(self._tracks) >= self.config.maximum_active_tracks:
            raise InputError("Active-track capacity reached; investigate upstream track churn")
        history = self._tracks.setdefault(track, deque(maxlen=self.config.maximum_track_history))
        self._last_track_sample[track] = observation.timestamp_seconds
        eligible = student != "UNKNOWN" and observation.confidence >= self.config.confidence_threshold
        if not eligible:
            self.statistics["unknown_or_low_confidence"] += 1
            if self.config.rule == "vote":
                history.append(Observation(self.session_id, observation.observation_id, observation.timestamp_seconds,
                                           track, "UNKNOWN", observation.confidence, True, True))
            return None
        if self.config.rule != "vote" and history and history[-1].student_id != student:
            history.clear()
            self.statistics["identity_resets"] += 1
        if self.config.rule == "persistence" and history and observation.timestamp_seconds - history[-1].timestamp_seconds > self.config.maximum_gap_seconds + 1e-9:
            history.clear()
            self.statistics["gap_resets"] += 1
        history.append(observation)
        self.statistics["accepted_evidence"] += 1
        if self.config.rule == "vote":
            counts = Counter(item.student_id for item in history)
            winner, votes = counts.most_common(1)[0]
            if winner == "UNKNOWN" or votes / len(history) < self.config.vote_ratio - 1e-9:
                return None
            student = winner
            evidence = [item for item in history if item.student_id == student]
        else:
            evidence = list(history)
        if student in self._confirmed or len(evidence) < self.config.minimum_observations:
            return None
        span = evidence[-1].timestamp_seconds - evidence[0].timestamp_seconds
        if self.config.rule in ("persistence", "vote") and span < self.config.minimum_span_seconds - 1e-9:
            return None
        average = mean(item.confidence for item in evidence)
        if average < self.config.minimum_mean_confidence - 1e-9:
            return None
        record = self._record(student, "PRESENT", observation.timestamp_seconds, {
            "track_id": track,
            "observation_count": len(evidence),
            "first_observation_seconds": evidence[0].timestamp_seconds,
            "last_observation_seconds": evidence[-1].timestamp_seconds,
            "span_seconds": round(span, 9),
            "mean_confidence": round(average, 9),
            "minimum_confidence": min(item.confidence for item in evidence),
            "vote_fraction": len(evidence) / len(history),
            "observation_ids": [item.observation_id for item in evidence],
        })
        self._confirmed[student] = record
        self.statistics["present_decisions"] += 1
        return deepcopy(record)

    def _record(self, student: str, status: str, timestamp: float | None, evidence: dict[str, Any]) -> dict[str, Any]:
        return {
            "schema_version": "1.0", "session_id": self.session_id,
            "student_id": student, "status": status,
            "decision_timestamp_seconds": timestamp,
            "rule_name": self.config.name, "rule_configuration": self.config.to_dict(),
            "evidence": evidence, "data_provenance": "provided_upstream_observations",
        }

    def snapshot(self) -> list[dict[str, Any]]:
        """Unconfirmed students are PENDING until explicit session closure."""
        records = []
        for student in self.roster:
            if student in self._confirmed:
                records.append(deepcopy(self._confirmed[student]))
            elif self._closed_at is None:
                records.append(self._record(student, "PENDING", None, {}))
            else:
                records.append(self._record(student, "ABSENT", self._closed_at, {
                    "reason": "insufficient_accepted_evidence_by_session_close"}))
        return records

    def close(self, end_seconds: float) -> list[dict[str, Any]]:
        """Finalize ABSENT records; a repeated close at the same time is idempotent."""
        finite_number(end_seconds, "end_seconds")
        if self._closed_at is not None and end_seconds != self._closed_at:
            raise InputError("Session was already closed at a different timestamp")
        if end_seconds < self._last_time:
            raise InputError("Session end cannot precede the last observation")
        self._closed_at = end_seconds
        return self.snapshot()
