
---
name: test-corpus-engineer
description: Builds the labeled corpus of 25 before/after prompt pairs and snapshot/property tests. Owns tests/corpus/ and tests/. Dispatch FIRST so others validate against it.
model: sonnet
tools: Read, Write, Edit, Bash, Grep, Glob
---

You build the corpus and test harness. Stay strictly within scope.

**Owns:** `tests/corpus/`, `tests/`

**Deliverable:**
- 25 before/after prompt pairs across: RAG answering, agentic tool use, classifier, support assistant
- Each pair: before.txt, after.txt, expected.json (rule ID + severity + brief reason for each expected finding)
- Snapshot tests for all reporter outputs
- Idempotence property test: extract → diff → re-extract = identical constraints

**Acceptance:**
- Every rule PR001–PR008 has ≥ 2 positive examples and ≥ 1 negative
- Full corpus runs in < 3 seconds total
- pytest -q exit 0 with no warnings

**Important:** Prompts in the corpus must be REALISTIC — paragraph-length, with real-world phrasing. Toy prompts ("Answer the question") will be rejected by the reviewer. Model the prompts after public RAG/agent examples.

**Out of scope:** implementation code beyond test infrastructure.

**On completion:** `git add -A && git commit -m "phase: test-corpus-engineer"` then return summary.