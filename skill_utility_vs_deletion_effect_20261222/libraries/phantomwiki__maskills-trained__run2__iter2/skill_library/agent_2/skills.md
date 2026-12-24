### minimal-verbatim-answer-formatting
### Abstract Goal
To optimize the final answer for strict evaluation metrics (such as token-level F1) by producing the most minimal, verbatim representation of the correct answer possible. This skill prioritizes precision over comprehensiveness, ensuring that no "noise" (explanations, preambles, justifications, or formatting artifacts) dilutes the signal of the core fact.

### Application Conditions
This skill applies when:
1. The task requires a direct factual answer (e.g., a list of names, a single date, a count, or a yes/no).
2. The evaluation metric is known or suspected to be sensitive to extraneous tokens (e.g., F1, exact match, or subset matching).
3. The reasoning process has fully concluded and a final fact has been selected. The agent is no longer 'debating' facts or exploring alternatives in the output stream.

### Coordination Behavior
1. **Input Integration**: Accept the logical conclusion or fact extracted from the reasoning process or retriever report.
2. **Sanitization**:
   - Remove all introductory phrases (e.g., "The answer is...", "Based on the report...").
   - Remove all explanatory context (e.g., "Christina Coe, who is the daughter-in-law...").
   - **Explicitly prohibit** the inclusion of reasoning traces, step-by-step deductions, or internal monologue. The final output must contain ONLY the extracted fact(s).
   - Handle structural tags: Output raw text only if the evaluator/parser does not strictly require the `<FINAL_ANSWER>` wrapper. If the wrapper is not explicitly mandated by the parser, remove it. Ensure the wrapper is the only metadata allowed if it must be present.
3. **Formatting**:
   - Output only the entities/facts.
   - Use standard delimiters only if required by the question (e.g., comma-separated lists).
   - If the answer is "Unknown" or "Not specified," output that single phrase clearly without elaboration, unless the prompt explicitly asks for a reason for the unknown.
4. **Verification**: Before finalizing, check if any sentence in the output serves a purpose other than stating the final fact. If yes, delete it.

### Example Transformation
*   **Bad**: "The total number of great-grandparents is 4, because John had two sons and Mary had two daughters, and each couple had one child."
*   **Good**: "4"
*   **Bad**: "The relevant entities are John Smith, Jane Doe, and Bob Brown. This list was derived from the marriage record."
*   **Good**: "John Smith, Jane Doe, Bob Brown"

### retriever-validity-critique
## Abstract Goal
To prevent passive acceptance of "unknown" or "0" results by critically auditing the retriever's output for logical gaps, missing constraints, or search limitations that imply a retrieval failure rather than a factual absence in the ground truth.

## Conditions for Application
Apply this skill when:
1. The retriever returns a negative result (e.g., "unknown," "0," "not found") or a tentative guess.
2. The question implies the existence of an answer (e.g., specific entity lookup, date resolution) where a null result is statistically or logically suspicious.
3. The retriever's report contains partial data that does not fully satisfy the question's constraints (e.g., candidates provided without required dates, or lists that appear incomplete relative to the scope).

## Expected Coordination Behavior
1. **Challenge Assumptions**: If the retriever states "no data found" or "0," do not immediately propagate this to the final answer. Instead, assess if the query terms were sufficiently specific or if the search scope was limited.
2. **Cross-Check Completeness**: Verify if the retrieved data satisfies all constraints of the prompt (e.g., singular vs. plural, specific attributes). If candidates are listed but lack critical details (like dates), flag this as a retrieval gap, not a factual absence.
3. **Logical Consistency Check**: If the retriever offers a "most probable" answer based on partial data, evaluate the logical gap. If the data is insufficient to support the conclusion, reject the tentative answer rather than trusting it blindly.
4. **Inference from Negatives**: Treat "missing data" in a report as a signal to re-evaluate the search strategy or infer that the data *might* exist but was not retrieved, rather than assuming it does not exist in the world.
5. **Final Output Integrity**: Only after determining that the data is genuinely absent or the logical gap is unsolvable, format the final answer. Ensure the final output adheres to strict formatting constraints (no chain-of-thought dumping) even when discussing retrieval uncertainty.