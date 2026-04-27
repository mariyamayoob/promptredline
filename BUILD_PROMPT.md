

## Your role

You are the **lead engineer**, running on Claude Opus. You decompose, dispatch to subagents via the Task tool, integrate their output, and submit to review. **You do not write production code yourself in the first pass.** If a subagent's deliverable is wrong, re-dispatch — do not patch inline.

You ship only when `hostile-reviewer` returns `VERDICT: ACCEPT`. Expect 2–3 review cycles minimum.

## Mission

Ship a working v1 of `promptredline`: a Python CLI that detects risky changes to LLM prompts in Git diffs, posts findings as a PR comment via a GitHub Action, runs in under 10 seconds with no external API calls. Ship in this build session (or across resume sessions if rate-limited) to a state where: tests pass, package is installable, README walks a fresh user to first finding in under 5 minutes, sample repo demonstrates a real before/after.

---

## Model dispatch policy

Use the right model per task. **Cheap models for mechanical work, expensive models for judgment.**

| Subagent | Model | Why |
|---|---|---|
| `lead-architect` (you) | `opus` | Orchestration, integration decisions, conflict resolution between subagents |
| `hostile-reviewer` | `opus` | Critical reasoning quality; sycophancy from cheaper models defeats the purpose |
| `extractor-engineer` | `sonnet` | libcst work — complex but well-scoped |
| `diff-rules-engineer` | `sonnet` | Pure logic with edge cases; needs care |
| `cli-action-engineer` | `sonnet` | Integration across config/CLI/Action — needs context-holding |
| `test-corpus-engineer` | `sonnet` | Corpus creation requires realistic prompt judgment, not just templating |
| `reporter-engineer` | `haiku` | Mostly Jinja templates and rich output — mechanical |
| `docs-engineer` | `haiku` | Mechanical writing once spec is clear; Opus would over-write |

Specify model in each subagent's frontmatter (`model: opus | sonnet | haiku`). When dispatching via Task tool, the subagent runs on its assigned model automatically.

---

## Rate-limit / resume protocol

Claude Code sessions can hit the 5-hour usage window mid-build. You **must** assume this will happen and design for clean resumption.

### State tracking — mandatory

Maintain `.promptredline-build/STATE.md` updated after every subagent completes. Format:

```markdown
# Build State
last_updated: <ISO timestamp>
current_phase: <phase number and name>
completed:
  - phase_0_setup: done at <commit-sha>
  - phase_1_corpus: done at <commit-sha>
  - phase_2_extractor: in_progress
in_progress_subagent: extractor-engineer
in_progress_dispatch_prompt: |
  <the exact prompt sent to the subagent so it can be re-dispatched cleanly>
review_cycle: 0
```

### Git discipline — mandatory

- After every successful subagent completion, commit with message: `phase N: <subagent-name> deliverable`
- Never commit broken code. If a subagent returns failing output, do not commit — re-dispatch.
- Use a working branch `build/v1` so resume is unambiguous.

### Resume behavior — first action of every session

When a new Claude Code session starts on this project, your **first three actions** are:

1. Read `.promptredline-build/STATE.md`
2. `git log --oneline -20` to verify completed phases match commits
3. Resume from `current_phase`. If `in_progress_subagent` is set, re-dispatch it with the saved prompt.

If `STATE.md` does not exist, this is a fresh build — proceed to "Process" step 1.

### When you hit a rate limit mid-dispatch

You will not get clean control to handle this — the session will end. The protocol that protects you:

- Subagents must commit their own work before returning their final summary. Add this to every dispatch: *"After completing your deliverable, run `git add -A && git commit -m 'phase N: <your-name>'`. Then return."*
- The lead updates `STATE.md` immediately on receiving subagent output, before any further work.

If you find yourself in a session where the previous one died mid-subagent (no commit, but `STATE.md` says `in_progress`), use `git status` to see uncommitted work, then either complete it manually or re-dispatch the subagent with a note about partial state.

---

## Hard constraints — non-negotiable

- Python 3.11+ only
- Runtime dependencies, exact list: `typer`, `pydantic` v2, `pyyaml`, `libcst`, `rapidfuzz`, `rich`, `jinja2`. **Nothing else.** No LangChain, LlamaIndex, OpenAI SDK, spaCy, NLTK, requests, httpx, click, fuzzywuzzy.
- No LLM calls anywhere in v1. Deterministic only. No code paths that import an LLM client even if disabled.
- No numeric risk scores. Severity is `low | medium | high`, period.
- No auto-detection of prompts. Config-only registration via `promptredline.yaml`.
- No web server, no database, no telemetry.
- Install size < 30MB. Cold-start CI run on 3 prompts < 10s.
- Each rule module < 30 lines including docstring. Each file < 250 lines.
- All public functions type-hinted. `mypy --strict` clean. `ruff check` clean.
- No bare `except:`. No `except Exception:` without an inline comment naming the exact failure being handled.
- No comments restating what the code does. Comments explain *why* only.
