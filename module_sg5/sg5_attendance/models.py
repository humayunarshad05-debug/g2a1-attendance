"""Validate the proposed V1 observation contract and attendance-rule configuration."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Observation validation (line 28); Decision configuration (line 65).

from dataclasses import asdict, dataclass
import math
from typing import Any


class InputError(ValueError):
    """A malformed input, incompatible interface, or invalid lifecycle operation."""


def finite_number(value: Any, field: str, minimum: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise InputError(f"{field} must be a finite number")
    if not math.isfinite(value) or value < minimum:
        raise InputError(f"{field} must be finite and >= {minimum}")
    return float(value)


def identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value or value != value.strip() or len(value) > 128:
        raise InputError(f"{field} must be a nonempty, trimmed string of at most 128 characters")
    return value


@dataclass(frozen=True)
class Observation:
    session_id: str
    observation_id: str
    timestamp_seconds: float
    track_id: str
    student_id: str
    confidence: float
    is_fresh: bool
    quality_valid: bool = True
    schema_version: str = "1.0"

    def __post_init__(self) -> None:
        for field in ("session_id", "observation_id", "track_id", "student_id"):
            identifier(getattr(self, field), field)
        finite_number(self.timestamp_seconds, "timestamp_seconds")
        finite_number(self.confidence, "confidence")
        if self.confidence > 1:
            raise InputError("confidence must be in [0, 1]; convert upstream distances explicitly")
        if type(self.is_fresh) is not bool or type(self.quality_valid) is not bool:
            raise InputError("is_fresh and quality_valid must be JSON booleans")
        if self.schema_version != "1.0":
            raise InputError("Only proposed schema_version 1.0 is supported")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Observation":
        if not isinstance(data, dict):
            raise InputError("Each observation must be a JSON object")
        try:
            return cls(**data)
        except TypeError as error:
            raise InputError(f"Invalid observation fields: {error}") from error

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class RuleConfig:
    name: str = "persistence_2s"
    rule: str = "persistence"
    confidence_threshold: float = 0.75
    minimum_observations: int = 3
    evidence_window_seconds: float = 5.0
    minimum_span_seconds: float = 2.0
    maximum_gap_seconds: float = 1.5
    minimum_mean_confidence: float = 0.80
    vote_ratio: float = 0.80
    minimum_sample_interval_seconds: float = 0.25
    maximum_track_history: int = 256
    maximum_active_tracks: int = 1024
    maximum_observation_ids: int = 100000

    def __post_init__(self) -> None:
        identifier(self.name, "name")
        if self.rule not in ("count", "persistence", "vote"):
            raise InputError("rule must be count, persistence, or vote")
        for field in ("confidence_threshold", "minimum_mean_confidence", "vote_ratio"):
            value = finite_number(getattr(self, field), field)
            if value > 1:
                raise InputError(f"{field} must be in [0, 1]")
        if self.vote_ratio <= 0.5:
            raise InputError("vote_ratio must exceed 0.5 to require a strict majority")
        for field in ("evidence_window_seconds", "maximum_gap_seconds"):
            if finite_number(getattr(self, field), field) == 0:
                raise InputError(f"{field} must be positive")
        for field in ("minimum_span_seconds", "minimum_sample_interval_seconds"):
            finite_number(getattr(self, field), field)
        if self.minimum_span_seconds > self.evidence_window_seconds:
            raise InputError("minimum_span_seconds cannot exceed evidence_window_seconds")
        for field in ("minimum_observations", "maximum_track_history", "maximum_active_tracks", "maximum_observation_ids"):
            value = getattr(self, field)
            if type(value) is not int or value < 1:
                raise InputError(f"{field} must be a positive integer")
        if self.minimum_observations < 2:
            raise InputError("At least two observations are required; isolated matches cannot confirm attendance")
        if self.maximum_track_history < self.minimum_observations:
            raise InputError("maximum_track_history must accommodate minimum_observations")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RuleConfig":
        if not isinstance(data, dict):
            raise InputError("Configuration must be a JSON object")
        try:
            return cls(**data)
        except TypeError as error:
            raise InputError(f"Invalid configuration fields: {error}") from error

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
