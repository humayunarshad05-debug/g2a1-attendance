"""Read module inputs and serialize records separately from decision logic."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Strict input loading (line 32); Separate LF-stable record serialization (line 61).

import csv
import json
from pathlib import Path
from typing import Any, Iterable

from .models import InputError, Observation, RuleConfig


def _reject_constant(value: str) -> None:
    raise InputError(f"Nonfinite JSON constant is prohibited: {value}")


def read_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"), parse_constant=_reject_constant)
    except (json.JSONDecodeError, UnicodeError) as error:
        raise InputError(f"Invalid JSON in {path}: {error}") from error


def write_text_lf(path: Path, text: str) -> None:
    """Write text with explicit LF endings on every Python we run on.

    Path.write_text() only grew a newline= argument in 3.10; open() takes it
    everywhere. Keeping LF explicit is what makes the dataset hashes reproducible
    when the module is cloned on Windows."""
    with path.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(path, json.dumps(data, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def load_config(path: Path) -> RuleConfig:
    return RuleConfig.from_dict(read_json(path))


def load_observations(path: Path) -> Iterable[Observation]:
    with path.open(encoding="utf-8-sig") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                yield Observation.from_dict(json.loads(line, parse_constant=_reject_constant))
            except (InputError, json.JSONDecodeError) as error:
                raise InputError(f"{path.name}, line {number}: {error}") from error


def load_roster(path: Path) -> list[str]:
    data = read_json(path)
    if not isinstance(data, dict) or set(data) != {"student_ids"} or not isinstance(data["student_ids"], list):
        raise InputError("Roster JSON must contain only a student_ids array")
    return data["student_ids"]


def load_session(path: Path) -> dict[str, Any]:
    from .models import finite_number, identifier
    data = read_json(path)
    if not isinstance(data, dict) or set(data) != {"session_id", "end_seconds", "data_provenance"}:
        raise InputError("Session requires session_id, end_seconds, data_provenance")
    identifier(data["session_id"], "session_id")
    finite_number(data["end_seconds"], "end_seconds")
    identifier(data["data_provenance"], "data_provenance")
    return data


def write_attendance(directory: Path, records: list[dict[str, Any]], events: list[dict[str, Any]], statistics: dict[str, int]) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    write_json(directory / "attendance.json", records)
    write_json(directory / "decision_events.json", events)
    write_json(directory / "processing_statistics.json", statistics)
    with (directory / "attendance.csv").open("w", newline="", encoding="utf-8") as stream:
        fields = ["session_id", "student_id", "status", "decision_timestamp_seconds", "rule_name",
                  "observation_count", "span_seconds", "mean_confidence", "data_provenance"]
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for record in records:
            row = {key: record.get(key) for key in fields}
            for key in ("observation_count", "span_seconds", "mean_confidence"):
                row[key] = record["evidence"].get(key)
            writer.writerow(row)
