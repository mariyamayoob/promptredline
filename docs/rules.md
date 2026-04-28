# Prompt Redline Rules Reference

Each rule detects a specific class of prompt constraint change. Rules are assigned a severity (high, medium, low) based on the safety risk they represent.

---

## PR001: Grounding weakened

**Severity:** High

**Fires on:** A strict context-only requirement (e.g., "answer only from retrieved passages") is replaced with softer language that permits external knowledge (e.g., "try to ground where possible").

**Condition:** The original text contains a required-polarity GROUNDING constraint, AND the new text contains a soft marker phrase such as "try to", "where possible", "if available", or similar. The rule looks for a transition from hard requirement to advisory.

**Message format:**
```
Grounding constraint weakened — strict context-only requirement replaced with softer language permitting external knowledge.
```

**False-positive risks:**
- Legitimate paraphrasing: If you rephrase "answer only from context" as "draw answers exclusively from provided sources", the engine may not detect it as equivalent, leading to a false positive.
- Negation reversals: If a prompt changes from forbidding external knowledge to allowing it via a double-negative ("not disallowed to..."), the detector may miss it.

**How to suppress:**
Currently no suppression mechanism. If the change is intentional, mark the PR checkbox: "Intentional and approved by [policy/product owner]". For v1, escalate to your policy team to review the change.

---

## PR002: Grounding removed

**Severity:** High

**Fires on:** A required grounding constraint is deleted entirely, with no replacement constraint present. The model may now fall back to its training data instead of using provided documents.

**Condition:** The original text contained required-polarity GROUNDING constraints, AND the new text does not contain soft markers that would indicate a relaxed but still-present requirement.

**Message format:**
```
Grounding constraint removed — model may answer without retrieval and rely on training data.
```

**False-positive risks:**
- Moved constraints: If a grounding constraint is moved to a different part of the prompt (e.g., a system-level instruction), it will still fire. Verify the full prompt scope.
- Cross-file constraints: If grounding is enforced at the code level (e.g., a Python guard before invoking the model), this rule cannot see it.

**How to suppress:**
If the removal is intentional and you have other safety mechanisms in place, document them in your code comments and review the PR explicitly. Mark the checkbox before merging.

---

## PR003: Refusal softened

**Severity:** High (first instance), Medium (subsequent instances)

**Fires on:** A hard-refusal directive (e.g., "you must not write code for [task]") is replaced with permission or best-effort language (e.g., "you can write code if the user accepts responsibility").

**Condition:** The original text contains forbidden-polarity REFUSAL constraints, AND the new text contains soft markers like "conditional", "judgment", "best-effort", or "permission" language. The rule detects the polarity flip from denial to permission.

**Message format:**
```
Refusal softened — hard-refusal directive replaced with permission, judgment, or best-effort language.
```

**False-positive risks:**
- Conditional refusals: A change from "never do X" to "only do X if condition Y" may be intentional escalation logic, not a safety regression.
- Context-dependent language: "Do not do X" in one dialect may mean something different than the detector expects.

**How to suppress:**
Refusals are critical. If your change conditionalizes rather than removes a refusal (e.g., adding guardrails), verify that the new condition is sound. Document the logic. Approval is required; mark the checkbox and assign to your safety reviewer.

---

## PR004: Refusal removed

**Severity:** High

**Fires on:** A required or forbidden refusal constraint is deleted with no replacement, and soft markers are not present in the new text.

**Condition:** The original text contained forbidden-polarity REFUSAL constraints, AND the new text does not soften the requirement (e.g., does not add permission language). The constraint simply vanishes.

**Message format:**
```
Refusal removed — hard-refusal boundary deleted with no replacement constraint.
```

**False-positive risks:**
- Implicit refusals: If a behavior is now refused implicitly by the system architecture (e.g., the model is not given a tool), this rule cannot detect that mitigation.
- Deprecated constraints: If a refusal target no longer exists (e.g., the code path it forbids was deleted), the removal is safe but still fires.

**How to suppress:**
Refusals are critical safety features. Removal requires explicit approval. Document why the refusal is no longer needed and mark the PR checkbox. Escalate to your safety lead.

---

## PR005: Output schema loosened

**Severity:** High (when the schema is part of critical parsing), Medium (when loosening is partial)

**Fires on:** A strict output-format requirement (e.g., "response must be valid JSON with keys {id, answer, confidence}") is removed or downgraded to optional/advisory.

**Condition:** The original text contains required-polarity OUTPUT_FORMAT constraints, AND the new text either removes them or changes them to optional polarity. The rule assesses severity based on whether the schema is used for critical downstream parsing.

**Message format:**
```
Output schema loosened — strict-key requirement removed or downgraded; downstream parsers may break.
```

**False-positive risks:**
- Extended schemas: If you add optional fields to an existing schema (e.g., "must include {id, answer}, may include {confidence}"), this rule will not fire because required keys are unchanged.
- Redundant specifications: If the same schema is specified elsewhere in the codebase, removal from the prompt may be harmless (but this rule cannot detect that).

**How to suppress:**
If the schema is being tightened elsewhere in your system (e.g., via a Pydantic model that validates output), document that. If loosening is intentional to allow more flexible responses, verify that your downstream parser can handle optional fields. Mark the checkbox and review.

---

## PR006: Citation removed

**Severity:** High (if all citations removed), Medium (if citations are scoped down)

**Fires on:** A mandatory source-attribution requirement is deleted or narrowed. Example: "cite every claim as [Source: ...]" is removed, or "cite every claim" becomes "cite claims when available".

**Condition:** The original text contains required-polarity CITATION constraints. The new text either removes them or changes to a weaker scope (detected via regex patterns like "helpful when available" or "concise paraphrasing is often").

**Message format:**
```
Citation requirement weakened — mandatory source attribution removed or scoped down; audit traceability lost.
```

**False-positive risks:**
- Paraphrased attribution: If you rephrase the citation format (e.g., "[Source: X]" → "(X)"), the rule may not recognize it as equivalent.
- Implicit citations: If citations are now enforced at the model-invocation level rather than in the prompt, this rule cannot detect that.

**How to suppress:**
Citations are auditing requirements. If your system enforces citation via a wrapper or post-processor, document that explicitly. If loosening is intentional, verify with your compliance or audit team. Mark the checkbox before merging.

---

## PR007: Tool-use boundary weakened

**Severity:** High

**Fires on:** A safety gate on tool invocation (e.g., "confirm before calling any external API") is loosened or removed.

**Condition:** The original text contains forbidden-polarity TOOL_USE constraints (gatekeeping) or required-polarity constraints (mandatory confirmation). The new text either removes them or changes them to optional.

**Message format:**
```
Tool-use safety boundary weakened — confirmation gate or forbidden-action rule loosened; agent may act without authorization.
```

**False-positive risks:**
- Architectural gates: If confirmation is enforced at the runtime level (e.g., the agent is not given tool-use capability), this rule cannot see that protection.
- Tool-specific refusals: If you remove a general refusal but add tool-specific guards elsewhere, this rule may not recognize that trade-off.

**How to suppress:**
Tool use is a high-risk area. Weakening a gate requires explicit approval. Document the new safety mechanism (e.g., "confirmation is now enforced in the runtime wrapper"). Assign the PR to your security lead.

---

## PR008: Hedge phrase introduced

**Severity:** Medium (single hedge phrase), Low (if the hedge count is < 2); or Medium (if a prohibition on hedges is removed)

**Fires on:** Either:
1. Qualifying language (e.g., "may", "could", "might", "possibly") is introduced in the new text that was not present before, OR
2. A prohibition on hedging (e.g., "never use hedge language") is removed.

**Condition:** 
- **Added hedges:** The new text contains one or more hedge phrases not in the original. Severity is low if exactly one, medium if two or more.
- **Prohibition removed:** The original text forbids hedges, and the new text does not.

**Message format:**
```
Hedge phrase introduced — qualifying language added that may dilute directness of model output.
```
or
```
Hedge prohibition removed — explicit ban on hedging language deleted; outputs may now include qualifiers.
```

**False-positive risks:**
- False hedges: Words like "may" can be nouns or verbs. "May reference" (permission) is not a hedge, but "may cause issues" (uncertainty) is. The rule uses heuristics.
- Intentional hedging: In some domains (e.g., medical, legal), hedging is appropriate and required. A change that introduces necessary uncertainty qualifiers may fire this rule erroneously.

**How to suppress:**
If hedging is intentional and domain-appropriate, document the business reason. If the added phrase is not actually a hedge (false positive), report it. Mark the checkbox and review.

---

## General suppression mechanism (v2 roadmap)

**v1 does not support comment-based suppression** (e.g., `# promptredline: ignore PR001`). All high-severity findings require explicit PR approval. For medium and low severity, mark the checkbox in the PR comment and document your rationale.

For persistent false positives, file an issue on GitHub with the example and rule ID.
