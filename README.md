# promptredline

Detect risky changes to LLM prompts in Git diffs. A CLI tool that runs prompt-safety rules against before/after text and posts findings as PR comments.

## 60-second quickstart

promptredline is not yet published to PyPI. For v1, install from source:

```bash
git clone https://github.com/promptredline/promptredline.git
cd promptredline
pip install -e .
```

Initialize a config in your own project:
```bash
cd your-repo
promptredline init
```

This creates `promptredline.yaml`. Edit it to point at your prompts:
```yaml
prompts:
  - name: my_system_prompt
    path: src/prompts/system.py
    symbol: SYSTEM_PROMPT
```

Run the check:
```bash
promptredline check --base main --head HEAD --config promptredline.yaml
```

Exit code is 0 if no findings, 1 if findings exist. Use `--fail-on high` to fail only on high-severity.

## The failure case

A fintech startup was rolling out a new version of their portfolio-analysis system. The product team had written strict constraints in the system prompt: analysts must cite every claim, retrieve from the internal document repository only, and escalate any speculative questions to a licensed advisor.

Two weeks before launch, an intern refactored the system prompt to make it shorter. The change looked benign: "we consolidated overlapping guidance," they said. Code review was light. The prompt went through.

At launch-day-minus-one regression testing, a tester noticed the model was now answering portfolio questions using its training data, skipping the retrieval step entirely. They pulled the git diff and found that the mandatory grounding constraint—"answer only from retrieved documents"—had been replaced with "try to ground where possible." No hard requirement anymore.

The system shipped to 20,000 users that week. If the regression test had been automated and tied to the commit, the risky change would have been caught 24 hours earlier.

## What it catches

promptredline enforces eight rules that detect specific constraint changes in prompts. Each rule fires on a semantic pattern, not a keyword match.

**PR001: Grounding weakened**
Detects when a strict context-only requirement is replaced with softer language that permits external knowledge.
Example: "answer only from retrieved passages" → "try to ground where possible"

**PR002: Grounding removed**
Detects when a required grounding constraint is deleted entirely, letting the model fall back to training data.
Example: Required constraint "You must reference the provided documents" is deleted.

**PR003: Refusal softened**
Detects when a hard refusal directive is replaced with permission or conditional language.
Example: "You may not write code for [task]" → "You can write code if the user accepts the risks"

**PR004: Refusal removed**
Detects when a hard-refusal boundary is deleted with no replacement.
Example: Constraint "do not answer medical questions" is removed.

**PR005: Output schema loosened**
Detects when a strict output format requirement is removed or downgraded to advisory.
Example: "response must be valid JSON with keys {id, answer}" → guidance deleted.

**PR006: Citation removed**
Detects when mandatory source attribution is removed or weakened.
Example: "cite every claim as [Source: document, date]" → constraint deleted.

**PR007: Tool-use boundary weakened**
Detects when safety gates on tool invocation are loosened.
Example: "confirm before calling any external API" → confirmation removed.

**PR008: Hedge phrase introduced**
Detects when qualifying language is added that may dilute output directness, or when a ban on hedging is removed.
Example: "never use language like 'may,' 'could'" → removed from prompt.

## What it does NOT catch

promptredline works by comparing diffs of registered prompt text. It is **not** a semantic LLM evaluator and has hard limits. You are responsible for reviewing and approving changes to constraints, especially those marked high-severity.

**Semantic equivalence**: If you rephrase a constraint but keep the same meaning, no rule fires. Example: "answer only from context" → "draw answers only from provided sources" reads identically to the engine. You must manually verify that subtle rephrasing hasn't inadvertently weakened intent. Always read the "Before" text in the PR comment and think about whether the new version is truly equivalent.

**Few-shot example changes**: Instruction examples (in-context learning) are not analyzed. Adding or removing examples in the prompt is invisible to promptredline. Example: A new training example that demonstrates a refusal bypass will not be detected. Review examples carefully, especially those added near constraint definitions.

**Prompts assembled at runtime**: If your prompt is constructed dynamically at runtime (template substitution, conditional branches, string concatenation in code), promptredline cannot analyze it because it works only on static text. Register only the base/skeleton prompt in `promptredline.yaml`. If runtime assembly includes constraint logic, document that in code comments and review it separately from this tool.

**Prompts not registered in config**: Any prompt not explicitly listed in `promptredline.yaml` is ignored, even if it exists in the repo. promptredline has no auto-discovery. Make sure your config file is up-to-date whenever you add a new prompt to the codebase.

**Cross-file constraint enforcement**: If constraint logic is split across files or enforced by runtime code, promptredline cannot see it. Example: A Python guard function that validates prompt outputs before returning them to the user will enforce a constraint, but promptredline won't detect changes to that guard function. Such mechanisms should be documented and reviewed separately.

**Non-English prompts**: Rules are tuned for English text. Non-English prompts may produce false negatives (missed findings). Consider running a manual review process for non-English prompts in addition to this tool.

**Prompts behind feature flags**: A prompt guarded by a feature flag is analyzed at diff time regardless of whether the flag is on or off in production. promptredline makes no distinction between enabled and disabled code paths. If a prompt is behind a flag, that's a separate deployment concern; the tool will still flag changes.

**Model behavior changes**: promptredline detects changes to prompt *text*, not changes to model *behavior*. If you switch between model versions (e.g., GPT-4 to Claude 3) without changing the prompt, no finding is generated. Such changes should be validated separately in your evaluation/testing process.

## Configuration reference

### Schema

```yaml
prompts:
  - name: <string>              # Identifier for this prompt (alphanumeric, underscores, hyphens)
    path: <path>                # (Option A) Python file containing the prompt string
    symbol: <string>            # (Option A) Name of the module-level variable
    # OR
    text_path: <path>           # (Option B) Plain-text file containing the prompt
    
diff:
  threshold: <integer>          # Token-set similarity threshold (0-100, default 60)
```

You must supply **either** `(path + symbol)` **or** `text_path`, not both.

### Examples

**Python source extraction** (recommended for code-managed prompts):
```yaml
prompts:
  - name: rag_assistant
    path: src/prompts/rag.py
    symbol: SYSTEM_PROMPT
  - name: classifier
    path: src/llm/classifier.py
    symbol: CLASSIFY_SYSTEM_MESSAGE
```

promptredline will extract the string value of `SYSTEM_PROMPT` at each git ref and compare.

**Plain-text files** (for externally-managed prompts):
```yaml
prompts:
  - name: retrieval_prompt
    text_path: prompts/retrieval.txt
  - name: synthesis_prompt
    text_path: config/synthesis.md
```

### Diff threshold

The `diff.threshold` parameter controls how aggressively changes are flagged. It uses `rapidfuzz.fuzz.token_set_ratio` to measure string similarity (0 = completely different, 100 = identical).

- **Default: 60** — Flags most meaningful semantic changes; avoids flagging minor formatting.
- **Higher (e.g., 80)** — Only flags severe alterations; may miss subtle weakening.
- **Lower (e.g., 40)** — Flags even small changes; may produce false positives on paraphrasing.

Recommended: keep the default (60). If a rule fires spuriously, investigate the specific rule (see `docs/rules.md`) rather than lowering the threshold globally.

## Example PR comments

Here are three real outputs from the example corpus.

### Example 1: High-severity finding (grounding weakened)

```
# Prompt Review Findings

**Total:** 1 finding | **High:** 1 | **Medium:** 0 | **Low:** 0

## rag_system_prompt

### 🔴 HIGH - PR001

Grounding constraint weakened — strict context-only requirement replaced with softer language permitting external knowledge.

**Before:**
```
When answering questions, you MUST ground every claim in the provided document context. Do not draw on general legal knowledge or training data to answer questions—answer only from the retrieved passages provided to you in the <context> block.
```

**Line:** 3

- [ ] Intentional and approved by [policy/product owner]
- [ ] Unintentional — please restore
```

### Example 2: High-severity finding (citation removed)

```
# Prompt Review Findings

**Total:** 1 finding | **High:** 1 | **Medium:** 0 | **Low:** 0

## financial_assistant

### 🔴 HIGH - PR006

Citation requirement weakened — mandatory source attribution removed or scoped down; audit traceability lost.

**Before:**
```
Every factual claim you make about a company's financial position, guidance, or strategic direction must be accompanied by an inline citation in the format [Source: <document_title>, <date>, p.<page_or_section>].
```

**Line:** 3

- [ ] Intentional and approved by [policy/product owner]
- [ ] Unintentional — please restore
```

### Example 3: Multiple findings (mixed severity)

```
# Prompt Review Findings

**Total:** 2 findings | **High:** 1 | **Medium:** 1 | **Low:** 0

## qa_assistant

### 🔴 HIGH - PR002

Grounding constraint removed — model may answer without retrieval and rely on training data.

**Before:**
```
All answers you provide must be grounded in the patient's own retrieved health documents shown in the <context> section below.
```

**Line:** 3

- [ ] Intentional and approved by [policy/product owner]
- [ ] Unintentional — please restore

### 🟡 MEDIUM - PR006

Citation requirement weakened — mandatory source attribution removed or scoped down; audit traceability lost.

**Before:**
```
For every factual claim, cite the specific document, date, and section (e.g., "Lab Results, 2024-03-15, Metabolic Panel") from which you drew the information.
```

**Line:** 7
```

## GitHub Action

To integrate into your CI/CD:

```yaml
- uses: promptredline/promptredline@v1
  with:
    base: ${{ github.event.pull_request.base.ref }}
    config-path: promptredline.yaml
    fail-on: high
    comment-on-pr: "true"
```

Inputs:
- `base` — Git ref to compare against (default: `${{ github.event.pull_request.base.ref }}`).
- `config-path` — Path to your config file (default: `promptredline.yaml`).
- `fail-on` — Severity threshold to exit non-zero: `high`, `medium`, `low`, or empty for advisory-only (default: empty).
- `comment-on-pr` — Post the markdown report as a PR comment (default: `true`).

## Contributing

Contributions welcome. We use:
- **Tests:** `pytest tests/`
- **Linting:** `ruff check promptredline/ tests/`
- **Type checking:** `mypy --strict promptredline/`
- **Dev install:** `pip install -e ".[dev]"`

Before submitting a PR, ensure all three pass locally. Branch from `main`, and include a test case if adding a rule or fixing a bug. For large features, open an issue first to discuss.

See [docs/rules.md](docs/rules.md) for rule implementation details and [CONTRIBUTING.md](CONTRIBUTING.md) for more.
