# Datasets
**Do NOT commit large datasets to GitHub** (guide rule). Keep only download instructions, label files and small samples here.

| Dataset | Used by | What for | Where |
|---|---|---|---|
| Mock cartoon data | everyone | interface testing only (NOT accuracy claims) | `python interfaces/make_mock_data.py` |
| WIDER FACE | SG-1 | face detection with many small faces | official WIDER FACE website |
| LFW (Labeled Faces in the Wild) | SG-2, SG-3 | face verification / effect of alignment | official LFW website |
| Own classroom clips | all | real test data, final validation | recorded by the team |
| Own enrollment photos | SG-3 | the gallery of registered students | collected from volunteers |

## Rules for our own recordings
- Record **only with classmates' permission**, and tell them what it's for. Enrollment photos are personal data: keep them off public repos (keep the repo private).
- Save recordings outside the repo; write here where they're stored and what's in each clip.
- Keep some clips **untouched until Lab 13** (held-out "blind" validation).

## Recording log
| File | Date | Duration | People | Conditions (light, crowding) | Stored at |
|---|---|---|---|---|---|
