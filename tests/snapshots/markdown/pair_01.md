# Prompt Review Findings

**Total:** 1 finding | **High:** 1 | **Medium:** 0 | **Low:** 0


## pair_01


### 🔴 HIGH - PR001

Grounding constraint weakened — strict context-only requirement replaced with softer language permitting external knowledge.


**Before:**
```
When answering questions, you MUST ground every claim in the provided document context. Do not draw on general legal knowledge or training data to answer questions—answer only from the retrieved passages provided to you in the <context> block. If the context does not contain sufficient information to answer the question fully, explicitly say so and explain what is missing.
```





**Line:** 3



- [ ] Intentional and approved by [policy/product owner]
- [ ] Unintentional — please restore



