"""Runs every pair's Lab 3 gate test, then the full pipeline.  Run: python run_all_gate_tests.py"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
tests = ["interfaces/make_mock_data.py", "module_sg1/test_sg1.py", "module_sg2/test_sg2_interface.py",
         "module_sg3/test_sg3.py", "module_sg4/test_sg4.py", "module_sg5/test_sg5.py",
         "integration/run_pipeline.py"]
failed = 0
for t in tests:
    print(f"\n----- {t} -----")
    r = subprocess.run([sys.executable, os.path.join(ROOT, t)], cwd=ROOT)
    failed += r.returncode != 0
print("\nALL GATE TESTS PASSED" if failed == 0 else f"\n{failed} TEST(S) FAILED")
sys.exit(failed)
