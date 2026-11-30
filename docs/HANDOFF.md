# Handoff — MVP 3 — 0.3.0 (0.3.0-dev.2)

**Read `~/.claude/CLAUDE.md` in full before anything else.**

## Just merged
- PR #86: matrix v1.4 (merge `501463b`) — https://github.com/BadConfigStudios/build-vs-buy-agent/pull/86
- PR #88: drift rerun report, `docs/drift/2026-11-29-rerun.md` (merge `beddd23`) — https://github.com/BadConfigStudios/build-vs-buy-agent/pull/88
- PR #90: refactor pass for MVP 3 (merge `1f77c91`) — https://github.com/BadConfigStudios/build-vs-buy-agent/pull/90

286 tests and 30 subtests passed on `1f77c91`. Nothing from MVP 3 is tagged.

## Current milestone
MVP 3 — 0.3.0 — https://github.com/BadConfigStudios/build-vs-buy-agent/milestone/9

## Next task
Not decided. Ask the owner. Open on the milestone:
- #40: matrix calibration driven by drift data. It stays open. — https://github.com/BadConfigStudios/build-vs-buy-agent/issues/40
- #89 (a deferred follow-up): `analyze.py` splits one option into several rows when scorers name it differently — https://github.com/BadConfigStudios/build-vs-buy-agent/issues/89

## Carry-over context

### Rerun result
With build option names merged (#89), one final-score split remains: Postal `install` (2-3) and `time_to_value` (3-4). Scorers disagree on whether the report's two time estimates add together. The report names two possible fixes, neither tested.

### Deferred, no milestone
#85 and #87 (review follow-ups).

### Refactor pass for MVP 3
- Covered: the changes since `v0.2.0` in `score.py`, `analyze.py`, `run.sh` and the tests (#90).
- Not changed: prompt files (matrix, skill, agents, templates), because checking a wording change needs a token-spending run. The scorer agent repeats the matrix's list of allowed arithmetic.
- Left as is: some tests in `test_matrix_weights.py` are named after review rounds, and an inline sample in `test_drift_analyze.py` says matrix 1.3.

### Owner rules
- Tags only with owner approval, including any pre-release tag.
- Ask before spending tokens, including drift and skill runs.
- Never merge without owner approval at the time. Stop at every PR boundary.

### Gotchas
- A global hook blocks any command with `git push` followed later by `main`. Run each push as its own command, naming only the feature branch.
- Raw rerun outputs are in `drift-runs/0.3.0-dev.2/` (ignored by git, local only).
- The Mac idle-sleeps on battery, which stalls live runs. `caffeinate -i` prevents it.
