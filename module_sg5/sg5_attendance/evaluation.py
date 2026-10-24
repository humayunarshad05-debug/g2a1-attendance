"""Measure student-session decisions and select a Week 6 candidate using development data."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Measured student-session outcomes (line 55); Development-only candidate selection and LF-stable reports (line 189).

import csv
import platform
from pathlib import Path
import statistics
import time
from typing import Any

from .engine import AttendanceEngine
from .io import load_config, load_observations, load_roster, load_session, read_json, write_json, write_text_lf
from .models import InputError
from .synthetic import sha256


def safe_ratio(numerator: int | float, denominator: int | float) -> float | None:
    """Undefined rates are null rather than invented perfect/zero scores."""
    return numerator / denominator if denominator else None


def calculate_metrics(tp: int, fp: int, fn: int, tn: int) -> dict[str, Any]:
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "student_sessions": tp + fp + fn + tn,
        "accuracy": safe_ratio(tp + tn, tp + fp + fn + tn),
        "precision": safe_ratio(tp, tp + fp), "recall": safe_ratio(tp, tp + fn),
        "f1": safe_ratio(2 * tp, 2 * tp + fp + fn),
        "false_attendance_rate": safe_ratio(fp, fp + tn),
        "missed_attendance_rate": safe_ratio(fn, fn + tp),
    }


def verify_dataset(directory: Path) -> dict[str, Any]:
    manifest = read_json(directory / "manifest.json")
    if manifest.get("data_provenance") != "synthetic" or manifest.get("generator_version") != "1.0":
        raise InputError("This Week 5 experiment command requires the versioned synthetic dataset")
    if sha256(directory / "roster.json") != manifest["roster_sha256"]:
        raise InputError("Roster hash mismatch; regenerate or explicitly version the dataset")
    seen = set()
    for case in manifest["cases"]:
        relative = Path(case["path"])
        resolved = (directory / relative).resolve()
        if not resolved.is_relative_to(directory.resolve()) or relative.is_absolute():
            raise InputError("Case path escapes the dataset directory")
        if case["path"] in seen or case["split"] not in ("development", "holdout"):
            raise InputError("Duplicate case or unsupported split in manifest")
        seen.add(case["path"])
        for name, digest in case["sha256"].items():
            if name not in ("session.json", "truth.json", "observations.jsonl") or sha256(resolved / name) != digest:
                raise InputError(f"Dataset hash mismatch in {case['path']}/{name}")
    return manifest


def evaluate_config(config_path: Path, directory: Path, manifest: dict[str, Any], split: str) -> dict[str, Any]:
    config = load_config(config_path)
    roster = load_roster(directory / "roster.json")
    counters = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    latencies: list[float] = []
    update_microseconds: list[float] = []
    case_results = []
    for case in manifest["cases"]:
        if case["split"] != split:
            continue
        case_directory = directory / case["path"]
        session = load_session(case_directory / "session.json")
        truth = read_json(case_directory / "truth.json")
        present = set(truth["present_student_ids"])
        if not present.issubset(set(roster)):
            raise InputError("Ground truth contains a student outside the roster")
        engine = AttendanceEngine(session["session_id"], roster, config)
        events = []
        for observation in load_observations(case_directory / "observations.jsonl"):
            start = time.perf_counter_ns()
            event = engine.update(observation)
            update_microseconds.append((time.perf_counter_ns() - start) / 1000)
            if event is not None:
                events.append(event)
        records = engine.close(session["end_seconds"])
        errors = []
        case_delays = []
        for record in records:
            student = record["student_id"]
            actual = student in present
            predicted = record["status"] == "PRESENT"
            category = "tp" if actual and predicted else "fp" if predicted else "fn" if actual else "tn"
            counters[category] += 1
            if category in ("fp", "fn"):
                errors.append({"student_id": student, "type": "false_attendance" if category == "fp" else "missed_attendance",
                               "actual": "PRESENT" if actual else "ABSENT", "predicted": record["status"],
                               "decision_timestamp_seconds": record["decision_timestamp_seconds"], "evidence": record["evidence"]})
            first_true = truth["first_true_observation_seconds"].get(student)
            if category == "tp" and first_true is not None:
                delay = record["decision_timestamp_seconds"] - first_true
                if delay < -1e-9:
                    raise InputError("Ground truth latency origin follows the correct decision")
                latencies.append(max(0, delay))
                case_delays.append({"student_id": student, "delay_seconds": max(0, delay)})
        case_results.append({"case": case["path"], "scenario": case["scenario"], "errors": errors,
                             "correct_decision_delays": case_delays,
                             "present_event_count": len(events), "statistics": dict(engine.statistics)})
    if not case_results:
        raise InputError(f"No cases available for {split}")
    metrics = calculate_metrics(**counters)
    metrics.update({
        "sessions": len(case_results), "correct_present_decisions_with_latency": len(latencies),
        "mean_decision_delay_seconds": statistics.mean(latencies) if latencies else None,
        "median_decision_delay_seconds": statistics.median(latencies) if latencies else None,
        "maximum_decision_delay_seconds": max(latencies) if latencies else None,
        "mean_update_microseconds": statistics.mean(update_microseconds) if update_microseconds else None,
        "p95_update_microseconds": sorted(update_microseconds)[max(0, int(0.95 * len(update_microseconds)) - 1)] if update_microseconds else None,
        "observations_processed": len(update_microseconds),
    })
    return {"configuration": config.to_dict(), "configuration_sha256": sha256(config_path),
            "split": split, "metrics": metrics, "case_results": case_results,
            "data_provenance": manifest["data_provenance"]}


def _percent(value: float | None) -> str:
    return "undefined" if value is None else f"{value * 100:.2f}%"


def _decimal(value: float | None, digits: int = 3) -> str:
    return "undefined" if value is None else f"{value:.{digits}f}"


def write_report(path: Path, summary: dict[str, Any]) -> None:
    selected = summary["selected_configuration"]
    lines = ["# Week 5 SG-5 experiment report", "", "**All attendance results below are measured on synthetic inputs.**",
             "No real classroom, face recognition, camera, or Jetson performance is claimed.", "",
             "## Question and controls", "",
             "How do count, persistence, and temporal voting change false/missed attendance and confirmation delay?",
             "All configurations use the same versioned inputs, roster, truth labels, timestamp units and metrics.",
             "A decision is evaluated once per enrolled student per session. Present means reliable identification",
             "during the declared session; it does not mean minimum class-duration attendance.", "",
             "## Selection protocol", "",
             "Selection uses development data only: minimize 5 * false attendance + missed attendance;",
             "then maximize F1, minimize mean correct-decision delay, and use configuration name to break remaining ties.",
             "The five-to-one error cost is an explicit engineering assumption, not the professor's marking formula.",
             "Seed-separated holdout cases are evaluated after selection. They use the same scenario generator,",
             "so this holdout tests reproducibility/seed variation rather than real-world generalization.", "",
             f"**Preliminary Week 6 candidate: `{selected['name']}`.**", "",
             "## Measured comparison", "",
             "| Split | Configuration | FP | FN | Precision | Recall | F1 | Accuracy | Mean delay (s) |", 
             "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for result in summary["results"]:
        metrics = result["metrics"]
        lines.append(f"| {result['split']} | {result['configuration']['name']} | {metrics['fp']} | {metrics['fn']} | "
                     f"{_percent(metrics['precision'])} | {_percent(metrics['recall'])} | {_percent(metrics['f1'])} | "
                     f"{_percent(metrics['accuracy'])} | {_decimal(metrics['mean_decision_delay_seconds'])} |")
    lines += ["", "Delay is reported only for correct PRESENT decisions with a known first true fresh observation.",
              "Missed cases are counted as FN and are never assigned zero delay. Undefined rates are JSON null.", "",
              "## Failure cases for the selected candidate", ""]
    chosen = next(result for result in summary["results"] if result["split"] == "development" and result["configuration"]["name"] == selected["name"])
    shown = set()
    for case in chosen["case_results"]:
        for error in case["errors"]:
            key = (case["scenario"], error["type"])
            if key not in shown:
                shown.add(key)
                lines.append(f"- `{case['scenario']}`: {error['type']} for {error['student_id']} (truth {error['actual']}, output {error['predicted']}).")
    if not shown:
        lines.append("No errors on these synthetic development cases; this would not establish classroom accuracy.")
    lines += ["", "A persistent confident upstream misidentification can survive every rule. Temporal logic cannot",
              "establish the correct identity when all supplied evidence is wrong. Very short visits, low-confidence",
              "evidence and track fragmentation can cause missed attendance. Evidence stays within a track until",
              "confirmation; this avoids pooling unrelated simultaneous tracks but can lose recall under track churn.", "",
              "## Processing-time measurements", "",
              f"Environment: {summary['environment']['python']} on {summary['environment']['platform']}.",
              "Times measure only engine.update(), including first-use/cold calls; JSON parsing and camera modules are excluded.",
              "These are descriptive development-host measurements, not end-to-end FPS or a Jetson benchmark.", "",
              "| Split | Configuration | Mean update (us) | P95 update (us) | Observations |",
              "|---|---|---:|---:|---:|"]
    for result in summary["results"]:
        metrics = result["metrics"]
        lines.append(f"| {result['split']} | {result['configuration']['name']} | {_decimal(metrics['mean_update_microseconds'])} | "
                     f"{_decimal(metrics['p95_update_microseconds'])} | {metrics['observations_processed']} |")
    lines += ["", "Timing varies with host load; attendance metrics and data/configuration hashes should reproduce exactly.", "",
              "## Week 6 decision", "",
              "Carry the selected configuration into quantitative testing with approved real SG-4 output and independently",
              "labelled student-session truth. Check confidence semantics, recognition freshness, camera coverage and",
              "the team's attendance policy before deployment. Tune on a development partition and retain separate real validation data.", "",
              "## Reproduction", "", "```text", "python -m sg5_attendance evaluate", "```", "",
              f"Dataset manifest SHA-256: `{summary['dataset_manifest_sha256']}`.",
              "See metrics.json for all counts/configurations/case errors and metrics.csv for a spreadsheet-friendly table."]
    write_text_lf(path, "\n".join(lines) + "\n")


def run_experiments(data_directory: Path, configuration_directory: Path, output: Path) -> dict[str, Any]:
    manifest = verify_dataset(data_directory)
    config_paths = sorted(configuration_directory.glob("*.json"))
    if not config_paths:
        raise InputError("No experiment configurations found")
    names = [load_config(path).name for path in config_paths]
    if len(names) != len(set(names)):
        raise InputError("Configuration names must be unique")
    development = [evaluate_config(path, data_directory, manifest, "development") for path in config_paths]

    def score(result: dict[str, Any]) -> tuple[float, float, float, str]:
        metrics = result["metrics"]
        return (5 * metrics["fp"] + metrics["fn"], -(metrics["f1"] or 0),
                metrics["mean_decision_delay_seconds"] if metrics["mean_decision_delay_seconds"] is not None else float("inf"),
                result["configuration"]["name"])

    selected = min(development, key=score)["configuration"]
    holdout = [evaluate_config(path, data_directory, manifest, "holdout") for path in config_paths]
    summary = {
        "data_provenance": "synthetic", "dataset_manifest_sha256": sha256(data_directory / "manifest.json"),
        "selection_partition": "development", "selection_objective": "5*FP+FN, then -F1, then delay, then name",
        "selected_configuration": selected, "results": development + holdout,
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "source_sha256": {path.name: sha256(path) for path in sorted(Path(__file__).parent.glob("*.py"))},
    }
    output.mkdir(parents=True, exist_ok=True)
    write_json(output / "metrics.json", summary)
    write_json(output / "selected_configuration.json", selected)
    write_report(output / "week5_report.md", summary)
    with (output / "metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["split", "configuration", *development[0]["metrics"].keys()]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for result in summary["results"]:
            writer.writerow({"split": result["split"], "configuration": result["configuration"]["name"], **result["metrics"]})
    return summary
