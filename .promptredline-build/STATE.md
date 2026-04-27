# Build State
last_updated: 2026-04-27T16:25:00Z
current_phase: 3_diff_rules
completed:
  - phase_0_setup: done at 7275516
  - phase_1_corpus: done at 433ad70
  - phase_2_extractor: done at da40272
in_progress_subagent: diff-rules-engineer
in_progress_dispatch_prompt: |
  See conversation. Contract:
  - promptredline/diff.py exposes diff_constraints(before: list[Constraint], after: list[Constraint]) -> Diff
  - promptredline/rules/engine.py exposes run(before: str, after: str, prompt_name: str) -> Report
  - 8 rules PR001..PR008 each in promptredline/rules/<name>.py, < 30 lines each
  Corpus integration tests at tests/test_corpus.py expect engine.run signature exactly.
review_cycle: 0

## Notes
- Branch: build/v1
- Python 3.12.10, git 2.49, uv available
- Shared data contract (Constraint, Diff, Finding, Report) in promptredline/models.py
- Polarity / ConstraintType are now StrEnum (3.11+).
- Extractor verified on pair_02: detects grounding/refusal/citation transitions correctly.
  One sentence can match multiple constraint types (e.g. "must be grounded" + "strictly prohibited"
  both fire); diff/rules layer must handle by-type matching cleanly.
- Corpus tests expect engine.run signature: run(before=..., after=..., prompt_name=...) -> Report
- Snapshots not pre-populated: harness skips when missing; reporter-engineer regenerates with
  UPDATE_SNAPSHOTS=1.
- pytest current state: 137 passed, 78 skipped, 0 warnings, 0.4s.
- ruff + mypy --strict clean across promptredline/.
