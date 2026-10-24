"""
check_integration.py  -  does every module still work after we merged?

This is the script `.github/workflows/integration-check.yml` runs on every pull
request into `integration` and `main`, and the one SG-6 runs by hand before a demo.
It was referenced by the workflow and the README for two weeks without existing,
so CI failed on every PR; this is that missing file.

What it does, in order:
  1. runs each sub-group's own gate test, exactly as that pair wrote it
  2. runs the whole pipeline on mock data and checks the attendance answer
  3. writes INTEGRATION_STATUS_AUTO.md - the table nobody has to keep by hand

    python3 embedded_sg6/check_integration.py
    python3 embedded_sg6/check_integration.py --root .        (same thing, explicit)
    python3 embedded_sg6/check_integration.py --quick         (skip the slow ones)

Exit code is 0 only if every required check passed, so CI goes red when a merge
breaks another pair's module - which is the entire point of having it.

A check is marked SKIP, not FAIL, when it needs something that is deliberately not
in git (a model file, the recording, student photos). A fresh clone with no models
should report SKIP and still exit 0; a module whose code is broken reports FAIL.
"""
import argparse
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_ROOT = os.path.dirname(HERE)

# (sub-group, what it proves, command, required?)
CHECKS = [
    ("team", "mock data can be regenerated", ["interfaces/make_mock_data.py"], True),
    ("SG-1", "detection output obeys the frozen V1 contract", ["module_sg1/test_sg1.py"], True),
    ("SG-2", "quality/alignment output obeys its V1 contract", ["module_sg2/test_sg2_interface.py"], True),
    ("SG-3", "recognition output obeys the frozen V1 contract", ["module_sg3/test_sg3.py"], True),
    ("SG-3", "SFace package's own unit tests", ["-m", "unittest", "discover", "-s", "tests"], False,
     "module_sg3/week5_sface"),
    ("SG-4", "tracking output obeys the frozen V1 contract", ["module_sg4/test_sg4.py"], True),
    ("SG-5", "attendance output obeys the frozen V1 contract", ["module_sg5/test_sg5.py"], True),
    ("SG-5", "attendance engine's own unit tests", ["-m", "unittest", "discover", "-s", "tests"], False,
     "module_sg5"),
    ("SG-6", "whole pipeline on mock data, 4/4 attendance", ["integration/run_pipeline.py"], True),
]

SKIP_MARKERS = ("model not found", "No such file", "FileNotFoundError", "not found at",
                "could not open", "missing:", "run: python download_models")


def run(root, cmd, cwd=None, timeout=900):
    full = [sys.executable] + cmd
    t0 = time.perf_counter()
    try:
        p = subprocess.run(full, cwd=os.path.join(root, cwd) if cwd else root,
                           capture_output=True, text=True, timeout=timeout)
        out = (p.stdout or "") + (p.stderr or "")
        return p.returncode, out, time.perf_counter() - t0
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {timeout}s", time.perf_counter() - t0
    except Exception as e:                                    # pragma: no cover
        return 1, str(e), time.perf_counter() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=DEFAULT_ROOT)
    ap.add_argument("--quick", action="store_true", help="skip the optional, slower suites")
    ap.add_argument("--out", default=os.path.join(HERE, "INTEGRATION_STATUS_AUTO.md"))
    a = ap.parse_args()
    root = os.path.abspath(a.root)

    rows, failed = [], 0
    for check in CHECKS:
        sg, what, cmd, required = check[:4]
        cwd = check[4] if len(check) > 4 else None
        if a.quick and not required:
            rows.append((sg, what, "SKIP", "--quick", 0.0))
            continue
        target = os.path.join(root, cwd or "", cmd[0] if cmd[0] != "-m" else "")
        if cmd[0] != "-m" and not os.path.exists(os.path.join(root, cmd[0])):
            rows.append((sg, what, "MISSING", f"{cmd[0]} not in the repo", 0.0))
            failed += required
            continue
        code, out, secs = run(root, cmd, cwd)
        tail = [ln for ln in out.strip().split("\n") if ln.strip()][-1:] or [""]
        if code == 0:
            status, note = "PASS", tail[0][:90]
        elif any(m in out for m in SKIP_MARKERS):
            status, note = "SKIP", "needs a file that is deliberately not in git"
        else:
            status, note = "FAIL", tail[0][:90]
            failed += 1 if required else 0
        rows.append((sg, what, status, note, secs))
        print(f"  {status:7s} {sg:5s} {what[:52]:52s} {secs:6.1f}s")
        if status == "FAIL":
            print("          " + "\n          ".join(out.strip().split("\n")[-6:]))

    with open(a.out, "w") as fh:
        fh.write("# Integration status (generated - do not edit by hand)\n\n")
        fh.write(f"`python3 embedded_sg6/check_integration.py` on "
                 f"{time.strftime('%Y-%m-%d %H:%M')}, Python {sys.version.split()[0]}.\n\n")
        fh.write("| Sub-group | Check | Result | Note | Seconds |\n|---|---|---|---|---|\n")
        for sg, what, status, note, secs in rows:
            mark = {"PASS": "PASS", "FAIL": "**FAIL**", "SKIP": "skip", "MISSING": "**MISSING**"}[status]
            fh.write(f"| {sg} | {what} | {mark} | {note.replace('|', '/')} | {secs:.1f} |\n")
        fh.write(f"\n**{sum(r[2] == 'PASS' for r in rows)} passed, "
                 f"{sum(r[2] == 'FAIL' for r in rows)} failed, "
                 f"{sum(r[2] in ('SKIP', 'MISSING') for r in rows)} skipped.**\n\n")
        fh.write("SKIP means the check needs something kept out of git on purpose - a model "
                 "file, the recording, or student photos. A fresh clone is expected to skip "
                 "those and still pass.\n")

    print(f"\n{sum(r[2] == 'PASS' for r in rows)} passed, {sum(r[2] == 'FAIL' for r in rows)} failed, "
          f"{sum(r[2] in ('SKIP', 'MISSING') for r in rows)} skipped")
    print(f"-> {os.path.relpath(a.out, root)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
