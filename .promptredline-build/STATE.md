# Build State
last_updated: 2026-04-27T00:00:00Z
current_phase: 2_extractor
completed:
  - phase_0_setup: done at 7275516
  - phase_1_corpus: in_progress (commit pending)
in_progress_subagent: none
in_progress_dispatch_prompt: |
  (next: extractor-engineer)
review_cycle: 0

## Notes
- Branch: build/v1
- Python 3.12.10, git 2.49, uv available
- Shared data contract (Constraint, Diff, Finding, Report) lives in promptredline/models.py;
  every subagent imports from there. Extending it is allowed if scoped, but no parallel definitions.
- Agent files in .claude/agents/: cli-action-engineer, diff-rules-engineer, docs-engineer,
  extractor-engineer, hostile-reviewer, reporter-engineer, test-corpus-engineer.
- Package installed editable; all 7 runtime deps importable (pydantic 2.13.0).
