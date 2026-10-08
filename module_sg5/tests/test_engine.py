"""Verify failure-sensitive attendance behavior rather than implementation details."""
# CHANGE NOTES (2026-10-05): Freshness regression (line 36); Temporal decision regression (line 95).

from dataclasses import replace
import unittest

from sg5_attendance import AttendanceEngine, InputError, Observation, RuleConfig


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.config = RuleConfig(name="test", rule="count", minimum_span_seconds=0)
        self.engine = AttendanceEngine("session", ["S001", "S002"], self.config)

    def observation(self, timestamp, student="S001", track="T1", oid=None, **changes):
        values = dict(session_id="session", observation_id=oid or f"{track}-{timestamp}",
                      timestamp_seconds=timestamp, track_id=track, student_id=student,
                      confidence=0.95, is_fresh=True, quality_valid=True)
        values.update(changes)
        return Observation(**values)

    def test_single_match_never_confirms(self):
        self.assertIsNone(self.engine.update(self.observation(0)))
        self.assertEqual(self.engine.snapshot()[0]["status"], "PENDING")
        self.assertEqual(self.engine.close(1)[0]["status"], "ABSENT")

    def test_three_independent_matches_confirm_with_evidence(self):
        self.engine.update(self.observation(0))
        self.engine.update(self.observation(0.5))
        record = self.engine.update(self.observation(1))
        self.assertEqual(record["status"], "PRESENT")
        self.assertEqual(record["evidence"]["observation_count"], 3)
        self.assertEqual(record["decision_timestamp_seconds"], 1)
        self.assertEqual(len(record["evidence"]["observation_ids"]), 3)

    def test_duplicates_with_new_timestamps_do_not_inflate_evidence(self):
        for timestamp in (0, 0.5, 1, 2, 3):
            self.assertIsNone(self.engine.update(self.observation(timestamp, oid="same-recognition")))
        self.assertEqual(self.engine.close(4)[0]["status"], "ABSENT")
        self.assertEqual(self.engine.statistics["duplicates_ignored"], 4)

    def test_cached_tracking_updates_do_not_inflate_evidence(self):
        self.engine.update(self.observation(0))
        for timestamp in (0.5, 1, 1.5, 2):
            self.engine.update(self.observation(timestamp, is_fresh=False))
        self.assertEqual(self.engine.close(3)[0]["status"], "ABSENT")

    def test_unknown_unenrolled_low_confidence_and_bad_quality_cannot_confirm(self):
        for changes in ({"student": "UNKNOWN"}, {"student": "outsider"},
                        {"confidence": 0.74}, {"quality_valid": False}):
            engine = AttendanceEngine("session", ["S001", "S002"], self.config)
            for timestamp in (0, 0.5, 1, 2):
                engine.update(self.observation(timestamp, **changes))
            self.assertTrue(all(row["status"] == "ABSENT" for row in engine.close(3)))

    def test_identity_switch_resets_count_evidence(self):
        self.engine.update(self.observation(0))
        self.engine.update(self.observation(0.5))
        self.engine.update(self.observation(1, student="S002"))
        self.engine.update(self.observation(1.5))
        self.assertIsNone(self.engine.update(self.observation(2)))
        self.assertEqual(self.engine.update(self.observation(2.5))["student_id"], "S001")

    def test_track_fragments_are_not_pooled(self):
        for timestamp, track in ((0, "T1"), (0.5, "T1"), (1, "T2"), (1.5, "T2")):
            self.assertIsNone(self.engine.update(self.observation(timestamp, track=track)))
        self.assertEqual(self.engine.close(2)[0]["status"], "ABSENT")

    def test_reentry_and_simultaneous_tracks_emit_only_one_record(self):
        events = []
        for timestamp, track in ((0, "T1"), (0.5, "T1"), (1, "T1"),
                                 (2, "T2"), (2.5, "T2"), (3, "T2")):
            result = self.engine.update(self.observation(timestamp, track=track))
            if result:
                events.append(result)
        self.assertEqual(len(events), 1)
        self.assertEqual(sum(row["student_id"] == "S001" for row in self.engine.close(4)), 1)

    def test_expired_history_cannot_confirm(self):
        self.engine.update(self.observation(0))
        self.engine.update(self.observation(0.5))
        self.assertIsNone(self.engine.update(self.observation(7)))
        self.assertEqual(self.engine.close(8)[0]["status"], "ABSENT")

    def test_window_boundary_is_inclusive(self):
        self.engine.update(self.observation(0))
        self.engine.update(self.observation(0.5))
        self.assertIsNotNone(self.engine.update(self.observation(5)))

    def test_high_frame_rate_does_not_create_independent_samples(self):
        for index in range(20):
            self.engine.update(self.observation(index * 0.01))
        self.assertEqual(self.engine.close(1)[0]["status"], "ABSENT")

    def test_persistence_requires_span_and_continuity(self):
        config = RuleConfig()
        engine = AttendanceEngine("session", ["S001"], config)
        for timestamp in (0, 0.4, 0.8):
            self.assertIsNone(engine.update(self.observation(timestamp)))
        self.assertIsNone(engine.update(self.observation(4)))
        self.assertIsNone(engine.update(self.observation(4.5)))
        self.assertIsNone(engine.update(self.observation(5)))
        self.assertIsNone(engine.update(self.observation(5.5)))
        self.assertIsNotNone(engine.update(self.observation(6)))

    def test_voting_tolerates_one_error_without_confirming_wrong_identity(self):
        config = RuleConfig(rule="vote", minimum_span_seconds=1, vote_ratio=0.8)
        engine = AttendanceEngine("session", ["S001", "S002"], config)
        result = None
        for index, student in enumerate(("S001", "S001", "S001", "S002", "S001")):
            result = engine.update(self.observation(index * 0.4, student=student))
        self.assertEqual(result["student_id"], "S001")
        self.assertEqual(result["evidence"]["vote_fraction"], 0.8)
        self.assertEqual(engine.snapshot()[1]["status"], "PENDING")

    def test_voting_tie_and_unknown_majority_do_not_confirm(self):
        config = RuleConfig(rule="vote", minimum_span_seconds=0, vote_ratio=0.8)
        for sequence in (("S001", "S002") * 4, ("UNKNOWN", "UNKNOWN", "UNKNOWN", "S001")):
            engine = AttendanceEngine("session", ["S001", "S002"], config)
            for index, student in enumerate(sequence):
                self.assertIsNone(engine.update(self.observation(index * 0.4, student=student)))

    def test_absence_waits_for_explicit_close(self):
        self.assertEqual([row["status"] for row in self.engine.snapshot()], ["PENDING", "PENDING"])
        self.assertEqual([row["status"] for row in self.engine.close(5)], ["ABSENT", "ABSENT"])
        self.assertEqual(self.engine.close(5), self.engine.close(5))
        with self.assertRaises(InputError):
            self.engine.close(6)
        with self.assertRaises(InputError):
            self.engine.update(self.observation(6))

    def test_session_isolation_and_timestamp_order(self):
        with self.assertRaises(InputError):
            self.engine.update(self.observation(0, session_id="other"))
        self.engine.update(self.observation(2))
        with self.assertRaises(InputError):
            self.engine.update(self.observation(1))
        with self.assertRaises(InputError):
            self.engine.close(1)
        second = AttendanceEngine("other", ["S001"], self.config)
        self.assertEqual(second.snapshot()[0]["status"], "PENDING")

    def test_mutating_returned_record_does_not_change_engine(self):
        for timestamp in (0, 0.5):
            self.engine.update(self.observation(timestamp))
        record = self.engine.update(self.observation(1))
        record["evidence"]["observation_ids"].clear()
        record["status"] = "ABSENT"
        self.assertEqual(self.engine.snapshot()[0]["status"], "PRESENT")
        self.assertEqual(len(self.engine.snapshot()[0]["evidence"]["observation_ids"]), 3)

    def test_conflicting_duplicate_id_is_rejected(self):
        self.engine.update(self.observation(0, oid="same"))
        with self.assertRaises(InputError):
            self.engine.update(self.observation(1, student="S002", oid="same"))

    def test_capacity_is_explicit_and_bounded(self):
        engine = AttendanceEngine("session", ["S001"], replace(self.config, maximum_observation_ids=2))
        engine.update(self.observation(0))
        engine.update(self.observation(0.5))
        with self.assertRaises(InputError):
            engine.update(self.observation(1))
        self.assertEqual(engine.snapshot()[0]["status"], "PENDING")

    def test_roster_is_checked(self):
        for roster in ([], ["S001", "S001"], ["UNKNOWN"], [""], "S001"):
            with self.assertRaises(InputError):
                AttendanceEngine("session", roster, self.config)

    def test_invalid_observations_and_configurations_are_rejected(self):
        for changes in ({"confidence": float("nan")}, {"confidence": float("inf")}, {"confidence": -0.1},
                        {"confidence": 1.1}, {"timestamp_seconds": -1}, {"timestamp_seconds": True},
                        {"is_fresh": "true"}, {"quality_valid": 1}, {"schema_version": "2.0"}):
            with self.assertRaises(InputError):
                self.observation(0, **changes)
        for changes in ({"minimum_observations": 1}, {"minimum_observations": True}, {"rule": "unknown"},
                        {"vote_ratio": 0.5}, {"minimum_span_seconds": 10}, {"evidence_window_seconds": 0}):
            with self.assertRaises(InputError):
                replace(self.config, **changes)


if __name__ == "__main__":
    unittest.main()
