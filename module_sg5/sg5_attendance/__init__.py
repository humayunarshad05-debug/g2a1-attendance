"""SG-5 attendance decisions, independently testable with timestamped identity evidence."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Public API imports (lines 4-5) and version/exports (lines 7-8).

from .engine import AttendanceEngine
from .models import InputError, Observation, RuleConfig

__version__ = "1.0.0"
__all__ = ["AttendanceEngine", "InputError", "Observation", "RuleConfig"]
