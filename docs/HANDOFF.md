# Handoff — 0.2.0 released

**Read `~/.claude/CLAUDE.md` in full before anything else.**

## Just merged
PR #76: release 0.2.0 (version and CHANGELOG date) — https://github.com/BadConfigStudios/build-vs-buy-agent/pull/76

`v0.2.0` is tagged on `9b24d35`. 259 tests and 30 subtests passed on that commit. No live skill run was done on `0.2.0`. #54 and the MVP 2 milestone are closed, and the 0.2.0 feature freeze ended with the release.

## Current milestone
None started. The next one is MVP 3 — 0.3.0 — https://github.com/BadConfigStudios/build-vs-buy-agent/milestone/9

The owner initiates each MVP. Ask before kickoff, and read `~/.claude/docs/mvp-versioning.md` first.

## Next task
Issue #40: feat: matrix calibration driven by drift data — https://github.com/BadConfigStudios/build-vs-buy-agent/issues/40

Also on the milestone:
- #77: `run.sh` does not redirect stdin — https://github.com/BadConfigStudios/build-vs-buy-agent/issues/77
- #66: some scorer replies include extra Agent tool text (moved from MVP 2) — https://github.com/BadConfigStudios/build-vs-buy-agent/issues/66

The order of #77 relative to #40 is not decided. #40 includes a drift harness rerun.

## Carry-over context

### Owner rules
- Tags only with owner approval, including any pre-release tag.
- Ask before spending tokens.
- Never merge without owner approval at the time. Stop at every PR boundary.

### Still open or untested from 0.2.0
- The tie rule's effect on ranking agreement figures is not measured.
- Not tested: the retry after a failed `mkdir`; extra permission prompts in normal use.
- Not tested live:
  - a skill run with the new report wording
  - retries, colliding slugs, abandoned runs, `report_instructions_ignored`, the build-only `unused_baggage` rule
  - the absolute run-directory path fix (#58) across a full run through `final.md`
  - the researcher read limit against a hostile file or page, and the scorer's leading-dash path rule (#59)
  - the post-review runner fixes (#61)
- The limits of the MVP 2 refactor pass are recorded on #54.

### Gotchas
- The Mac idle-sleeps on battery, which stalls live runs. `caffeinate -i` prevents it.
- A global hook blocks any command with `git push` followed later by `main` (for example, chained with `gh pr create --base main`). Run the push as its own command.
- Drift run outputs are in `drift-runs/<version>/` (ignored by git, local only).
