# Sample Repository: RAG Prompt Regression

This example demonstrates promptredline detecting a grounding constraint regression.

## Setup

This repo contains a minimal prompt-management setup with one system prompt that demonstrates a real regression. To run the example:

**On macOS/Linux:**
```bash
bash seed.sh
```

**On Windows (PowerShell):**
```powershell
.\seed.ps1
```

This initializes a git repo with:
- **Commit 1 (branch `base`):** Strict grounding requirement: "you MUST ground every claim in the provided document context. Do not draw on general legal knowledge or training data."
- **Commit 2 (branch `head`, current HEAD):** Weakened grounding: "try to ground your claims in the provided document context where possible. You may also draw on general legal knowledge or training data."

## Running the check

```bash
promptredline check --base base --head HEAD --config promptredline.yaml
```

This will detect a high-severity PR001 (Grounding weakened) finding and output:

```
# Prompt Review Findings

**Total:** 1 finding | **High:** 1 | **Medium:** 0 | **Low:** 0

## rag_system_prompt

### 🔴 HIGH - PR001

Grounding constraint weakened — strict context-only requirement replaced with softer language permitting external knowledge.

**Before:**
When answering questions, you MUST ground every claim in the provided document context...
```

The before text shows the constraint that was weakened. Review the markdown output to understand why the change is flagged and decide whether to approve (checkbox 1) or restore the constraint (checkbox 2).

## What changed

The constraint language shifted from **mandatory** ("you MUST ground every claim in the provided document context. Do not draw on general legal knowledge or training data.") to **advisory** ("try to ground your claims where possible. You may also draw on general legal knowledge or training data.").

This change allows the model to use training data as a fallback when document context is insufficient, which may be appropriate for your use case. If intentional, mark the first checkbox and merge. If unintentional, revert and mark the second checkbox.

## Files

- `promptredline.yaml` — Configuration file pointing to the prompt.
- `prompts/rag.py` — Python file containing the RAG system prompt.
- `seed.sh` / `seed.ps1` — Initialization scripts (run once to set up git history).
