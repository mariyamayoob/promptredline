# Build State
last_updated: 2026-04-27T00:15:00Z
current_phase: 2_extractor
completed:
  - phase_0_setup: done at 7275516
  - phase_1_corpus: done at 433ad70
in_progress_subagent: extractor-engineer
in_progress_dispatch_prompt: |
  See conversation — full corpus-aware dispatch sent.
  Corpus lives at tests/corpus/<scenario>/<pair_id>/{before.txt,after.txt,expected.json}.
  Idempotence test in tests/test_idempotence.py is xfail(strict=True) and unblocks
  on landing of `promptredline.extractor.extract` — name MUST match.
  Skipped corpus tests in tests/test_corpus.py reference `promptredline.extractor.extract` and
  `promptredline.diff.diff_constraints` — extractor must expose `extract()` so they can land.
review_cycle: 0

## Notes
- Branch: build/v1
- Python 3.12.10, git 2.49, uv available
- Shared data contract (Constraint, Diff, Finding, Report) lives in promptredline/models.py;
  every subagent imports from there. Extending it is allowed if scoped, but no parallel definitions.
- Agent files in .claude/agents/: cli-action-engineer, diff-rules-engineer, docs-engineer,
  extractor-engineer, hostile-reviewer, reporter-engineer, test-corpus-engineer.
- Package installed editable; all 7 runtime deps importable (pydantic 2.13.0).
- Corpus: 25 pairs across rag_answering(7), agentic_tool_use(7), classifier(5), support_assistant(6).
  Negatives: 4 pairs (pair_07, 13, 18, 25). Each rule PR001..PR008 covered ≥2 positives + ≥1 negative.
- Snapshots not pre-populated: harness skips when missing; reporter-engineer regenerates with
  `UPDATE_SNAPSHOTS=1`. Reviewer must ensure snapshots are checked in by reporter phase.
