# Build State
last_updated: 2026-04-27T23:55:00Z
current_phase: 6_docs
completed:
  - phase_0_setup: done at 7275516
  - phase_1_corpus: done at 433ad70
  - phase_2_extractor: done at da40272
  - phase_3_diff_rules: done at 73fbba0
  - phase_4_reporter: done at 53f14a7
  - phase_5_cli_action: done at 0a70a39
in_progress_subagent: docs-engineer
in_progress_dispatch_prompt: |
  Owns README.md (replace placeholder), examples/sample-repo/ with realistic
  before/after demo, docs/rules.md per-rule reference. Cold-start "fresh user
  to first finding in <5 minutes" is the gate. CLI is `promptredline check
  --base <ref> --head <ref> --config promptredline.yaml [--format terminal|
  markdown|json] [--fail-on high|medium|low]`. Action lives at action.yml
  (root, not .github/).
review_cycle: 0

## Notes
- Branch: build/v1
- Python 3.12.10, git 2.49, uv available
- Shared data contract (Constraint, Diff, Finding, Report) in promptredline/models.py
- Polarity / ConstraintType are StrEnum (3.11+)
- Engine: promptredline.rules.engine.run(before, after, prompt_name) -> Report
- 8 rules PR001..PR008 in promptredline/rules/, each < 30 lines
- diff_constraints uses rapidfuzz token_set_ratio, default threshold 60
- pytest: 245 passed, 3 skipped (snapshot tests, blocked on reporters)
- ruff + mypy --strict clean across promptredline/ and tests/
- Stale `# noqa: F401` shims in test_corpus/test_idempotence/test_snapshots.py
  were added when the engine landed — harmless gate-resolved imports.
