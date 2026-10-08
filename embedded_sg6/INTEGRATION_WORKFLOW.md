# Integration workflow (branches and merging rules)

## Branches

| Branch | Purpose | Who writes to it |
|---|---|---|
| `main` | Stable, submitted version | Only via pull request from `integration` |
| `integration` | Shared, tested branch that runs on the Jetson | Only via pull requests from subgroup branches |
| `sg1/...`, `sg2/...`, ... `sg6/...` | Each subgroup's own work, e.g. `sg2/fix-file-names` | That subgroup |

## Rules

1. **Never commit straight to `main` or `integration`.** Work on your own
   branch, then open a pull request (PR) into `integration`.
2. **Every PR runs the integration check automatically** (GitHub Actions,
   `.github/workflows/integration-check.yml`). A PR can only be merged when the
   check is green.
3. **Interfaces are frozen.** Files in `interfaces/` define what each subgroup
   hands to the next (SG1 → SG2 → SG3 ...). Changing them needs a PR approved
   by **both** subgroups on either side of that interface.
4. **One reviewer from another subgroup** approves each PR.
5. **Link the board:** write `Closes #<issue>` in the PR description so the
   card moves to Done when the PR is merged.
6. SG6 merges `integration` into `main` once a week after running
   `check_integration.py` on the Jetson.

## Protecting the branches (repo owner, once)

Repo → **Settings → Branches → Add branch ruleset** (or "Add rule"):

- Branch name pattern: `integration` (then repeat for `main`)
- Tick **Require a pull request before merging** (1 approval)
- Tick **Require status checks to pass** → select **integration-check**
- Save

## Mock inputs (no subgroup waits for another)

Each downstream subgroup tests with a **mock** of its upstream input, stored
in the repo, e.g. `module_sg2/mock_sg1.py` produces SG1-style face boxes and
landmarks so SG2 can be tested without running SG1. Every subgroup that
consumes another subgroup's output must have such a mock, and its tests must
use it.
