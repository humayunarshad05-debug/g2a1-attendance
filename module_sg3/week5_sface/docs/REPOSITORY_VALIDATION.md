# Validation before SG3 upload

Base revision: d7a2318b85ffb44e78bc06c284173e73e7e24dbf.

- Week 5 module tests: 11 passed on Windows, Python 3.12, OpenCV 4.11.
- Team V1 adapter test: passed against `interfaces.validate.validate_sg3`; covers known/unknown and cosine/L2 mappings.
- Existing SG3 baseline gate: 77/77 mock identities matched; passed.
- Existing SG1, SG4 and SG5 gates: passed.
- Full repository gate runner: not green. Unchanged SG2 test imports missing `sg2_quality_align`; unchanged integration runner raises `KeyError: reject_reason` during mock enrollment.

The SG2 and integration files have not been modified by this branch. These blockers need their owners' follow-up before claiming a passing full-team integration. The new SFace adapter is opt-in and does not replace the current runner's recognizer automatically.

Model execution and local webcam availability evidence are documented separately. No student images, real student gallery, webcam frames or virtual environment are uploaded. Model binaries are retrieved by the checksum-verifying downloader.
