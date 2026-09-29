# Lab 3 Submission Checklist (Phase-I Exit Gate)

The guide asks for: **frozen V1 interface, mock/test inputs, dataset/test samples, metrics, experimental plan**.
Gate test: **mock input → module → correct interface output.**

## Team level (lead)
- [ ] `interfaces/INTERFACES.md` agreed & change log dated (**V1 frozen**)
- [ ] Sub-group diagram: `documentation/lab1_system_definition.md`
- [ ] Leader chosen & written down
- [ ] GitHub repo + project board, all 12 members added
- [ ] `python run_all_gate_tests.py` → ALL PASS (show this live in the lab)
- [ ] Status board updated: `documentation/status_board.md`

## Every pair (in its own module README): each item already drafted, pairs must CHECK and EDIT
| Item | SG-1 | SG-2 | SG-3 | SG-4 | SG-5 | SG-6 |
|---|---|---|---|---|---|---|
| Lab 1 problem definition | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Lab 2 candidate approaches (2-3) + baseline | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Interface section agreed | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Mock input exists | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Dataset / test samples chosen | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Metrics defined | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Experiment plan written | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| Gate test passes (`test_sgX.py`) | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |
| **Both members can answer "Be ready to explain"** | ☐ | ☐ | ☐ | ☐ | ☐ | ☐ |

## What to say at the gate demo (30 seconds per pair)
"Our module takes **[input]** and gives **[output]**. Here is our test: it loads the mock input, runs our baseline **[method]**, and the output passes the frozen interface check. Our metrics will be **[metrics]**, and in Labs 5–6 we'll compare **[method A vs B vs C]** on **[dataset]**."
