"""Verify metric definitions, synthetic reproducibility, and genuine CLI execution."""
# CHANGE NOTES (2026-10-05): Independent metric arithmetic (line 18); Dataset hashes, line endings, and split regression (line 41).

import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from sg5_attendance.cli import ROOT, main
from sg5_attendance.evaluation import calculate_metrics, evaluate_config, verify_dataset
from sg5_attendance.models import InputError
from sg5_attendance.synthetic import generate_dataset, make_case


class EvaluationTests(unittest.TestCase):
    def test_confusion_metrics_match_hand_calculation(self):
        metrics = calculate_metrics(tp=6, fp=2, fn=3, tn=9)
        self.assertEqual(metrics["student_sessions"], 20)
        self.assertAlmostEqual(metrics["precision"], 6 / 8)
        self.assertAlmostEqual(metrics["recall"], 6 / 9)
        self.assertAlmostEqual(metrics["f1"], 12 / 17)
        self.assertAlmostEqual(metrics["accuracy"], 15 / 20)
        self.assertAlmostEqual(metrics["false_attendance_rate"], 2 / 11)

    def test_undefined_rates_are_null(self):
        metrics = calculate_metrics(0, 0, 0, 4)
        self.assertIsNone(metrics["precision"])
        self.assertIsNone(metrics["recall"])
        self.assertIsNone(metrics["f1"])
        self.assertEqual(metrics["accuracy"], 1)

    def test_scenario_generation_reproduces_exactly(self):
        self.assertEqual(make_case("brief_false_burst", 100, "development"),
                         make_case("brief_false_burst", 100, "development"))
        case = make_case("persistent_wrong_identity", 100, "development")
        self.assertEqual(case["truth"]["present_student_ids"], ["S001"])
        self.assertTrue(all(item["student_id"] == "S006" for item in case["observations"]))

    def test_dataset_hashes_and_seed_separation(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            generated = generate_dataset(directory)
            self.assertEqual(generated, verify_dataset(directory))
            development_seeds = {case["seed"] for case in generated["cases"] if case["split"] == "development"}
            holdout_seeds = {case["seed"] for case in generated["cases"] if case["split"] == "holdout"}
            self.assertFalse(development_seeds & holdout_seeds)
            first_case = directory / generated["cases"][0]["path"] / "observations.jsonl"
            self.assertNotIn(b"\r", first_case.read_bytes())
            self.assertNotIn(b"\r", (directory / "manifest.json").read_bytes())
            first_case.write_text(first_case.read_text() + "\n", encoding="utf-8")
            with self.assertRaises(InputError):
                verify_dataset(directory)

    def test_cli_demo_writes_records_and_truthful_provenance(self):
        with tempfile.TemporaryDirectory() as temporary, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main(["demo", "--output", temporary]), 0)
            records = json.loads((Path(temporary) / "attendance.json").read_text())
            self.assertEqual(records[0]["status"], "PRESENT")
            self.assertEqual(records[-1]["status"], "ABSENT")
            self.assertTrue(all(record["data_provenance"] == "synthetic" for record in records))

    def test_cli_returns_nonzero_for_bad_input(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["demo", "--scenario", "../outside"]), 2)

    def test_false_burst_is_rejected_by_persistence_but_not_count(self):
        manifest = verify_dataset(ROOT / "data")
        count = evaluate_config(ROOT / "configs" / "baseline_count.json", ROOT / "data", manifest, "development")
        persistence = evaluate_config(ROOT / "configs" / "persistence_2s.json", ROOT / "data", manifest, "development")
        count_cases = [case for case in count["case_results"] if case["scenario"] == "brief_false_burst"]
        persistence_cases = [case for case in persistence["case_results"] if case["scenario"] == "brief_false_burst"]
        self.assertTrue(all(any(error["type"] == "false_attendance" for error in case["errors"]) for case in count_cases))
        self.assertTrue(all(not any(error["type"] == "false_attendance" for error in case["errors"]) for case in persistence_cases))


if __name__ == "__main__":
    unittest.main()
