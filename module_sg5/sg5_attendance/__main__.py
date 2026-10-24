"""Run the SG-5 command-line interface with python -m sg5_attendance."""
from __future__ import annotations
# CHANGE NOTES (2026-10-05): Module command entry point; see lines 4-7.

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
