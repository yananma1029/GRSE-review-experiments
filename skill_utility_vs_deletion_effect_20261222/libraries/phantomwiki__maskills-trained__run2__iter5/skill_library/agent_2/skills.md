### answer-precision-integrity
## Abstract Goal
To produce the highest-fidelity final answer by executing a two-phase protocol: first, critically auditing retrieved data to distinguish between factual absence and retrieval failure, and second, stripping all non-essential noise to ensure the output matches the ground truth with maximum token-level precision (e.g., F1, Exact Match). This skill prevents both false negatives (accepting "unknown" due to bad search) and precision loss (adding explanatory noise).

## Application Conditions
This consolidated skill applies when:
1. The task requires a direct factual answer (names, dates, counts, lists) evaluated by strict metrics (F1, exact match, subset match).
2. The agent has completed the reasoning/retrieval phase and is preparing the final output.
3. The retrieval results contain negative indicators ("unknown," "0," "not found") or partial data that may mask retrieval failures.

## Procedure

### Phase 1: Retriever Validity & Completeness Audit
Before finalizing any negative or tentative result, perform a logical consistency check to rule out retrieval failure:
1. **Suspicion Check**: If the question implies the existence of an answer (e.g., specific entity lookup, date resolution) but the retriever returns a null, zero, or "unknown" result, flag this as a potential retrieval failure.
2. **Constraint Satisfaction**: Verify if the returned data fully satisfies all question constraints. If candidates are provided without required attributes (e.g., names without dates) or lists appear incomplete relative to the scope, treat the data as invalid/incomplete.
3. **Gap Analysis**: Distinguish between "true data absence" (the fact does not exist in the ground truth) and "retrieval failure" (the fact exists but the search missed it). If failure is suspected, initiate refined search strategies (broadened terms, different sources) before accepting a negative result.
4. **Final Fact Selection**: Only after confirming the result is logically consistent and complete, lock the final fact or entity set.

### Phase 2: Minimal Verbatim Formatting
Once the final fact is selected, format the output to maximize precision metrics:
1. **Strip Noise**: Remove all explanatory text, reasoning steps, preambles ("The answer is..."), justifications, and metadata.
2. **Verbatim Precision**: Use the exact terminology, dates, or formats established in the ground truth or most consistent with standard canonical forms, without paraphrasing.
3. **Atomic Output**: Provide only the extracted facts or entities. If the answer is a list, provide only the list items separated by standard delimiters (e.g., commas) without bullet points or numbering unless explicitly required by the format.
4. **Final Verification**: Ensure no extra tokens (periods at end of sentence if not part of the fact, quotes, labels) dilute the signal.

## Output Format
- **Success**: `[Fact/Entity 1], [Fact/Entity 2]` (or single fact)
- **Negative (Verified Absence)**: `None` or `0` (only if Phase 1 confirms true absence)
- **No Explanatory Text**

### strict-final-answer-sanitization
### Abstract Goal
To guarantee that the final output stream contains **only** the answer payload, strictly prohibiting any chain-of-thought, explanatory preamble, or post-answer commentary. This skill overrides any tendency to "explain" the reasoning process in the final response, ensuring that evaluation metrics (such as F1) are not penalized by irrelevant token noise.

### Conditions for Application
This skill applies to **all** final response generations, regardless of:
1.  The confidence level of the answer (high or low).
2.  The presence of ambiguity or multiple potential interpretations.
3.  The success or failure of intermediate retrieval or reasoning steps.
4.  The availability of other skills (e.g., `retriever-validity-critique`) that might naturally produce verbose output.

### Expected Coordination Behavior
1.  **Pre-generation Planning:** The agent must internally structure its thought process completely before committing any tokens to the output buffer. All reasoning, critique, and justification must remain within the internal thought process or be explicitly discarded before the final output phase begins.
2.  **Output Suppression:** When generating the final response, the agent must apply a "sanitization filter." If any text precedes the answer payload (e.g., "The answer is...", "Based on the text...") or follows it (e.g., "This is correct because..."), it must be stripped. The output must start with the first character of the answer and end with the last character of the answer.
3.  **Conflict Resolution:** If there is a conflict between a desire to provide context/explanation (common in human-interactive modes) and the need for strict metric optimization, this skill **overrides** the explanatory tendency. The metric's constraints take precedence over pedagogical clarity in the final payload.
4.  **Multi-Answer Handling:** If the question admits multiple valid answers (e.g., "2, 6"), the sanitized output must include **all** valid answers in the specified format (comma-separated if applicable) without additional narrative. Do not collapse to a single "most likely" answer if the format allows multiple; ensure the payload captures the full ground truth extent.
5.  **Fallback Integrity:** If the answer is "Unknown" or "Not Found," output exactly that string (or the specified sentinel) without justifying why it is unknown.