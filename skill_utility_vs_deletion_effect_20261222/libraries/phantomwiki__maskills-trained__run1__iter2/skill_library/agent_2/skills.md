## Abstract Goal
To maximize precision and accuracy by strictly decoupling logical reasoning from the final output, and by enforcing a "verify or refuse" protocol when upstream data is flawed, incomplete, or logically inconsistent.

## Conditions for Application
This skill applies when:
1.  Receiving a report or facts from a teammate (e.g., Agent 1).
2.  The received facts contain logical gaps, contradictions, or ambiguous lineage/definitions.
3.  The instructions require a specific format for the final answer (e.g., `<FINAL_ANSWER>` tag).

## Expected Coordination Behavior
1.  **Independent Verification (The "Trust but Verify" Step):**
    *   Do not blindly accept the conclusion provided by the upstream agent.
    *   Cross-check the provided facts against the original query constraints.
    *   Look for missing branches (e.g., paternal vs. maternal), ambiguous definitions (e.g., niece vs. cousin), or generation gaps.
    *   If the upstream report is incomplete or logically unsound, identify the specific inconsistency.

2.  **Refusal to Hallucinate (The "Unknown" Protocol):**
    *   If the verified facts do not logically support a definitive answer, **do not** force a conclusion.
    *   Do not invent connections to "save" the answer.
    *   Output exactly `Unknown` or `Insufficient Information` in the final answer slot.

3.  **Minimal Faithful Output (The "Raw Value" Rule):**
    *   The `<FINAL_ANSWER>` tag must contain **only** the raw answer values (e.g., `0, 1, 2` or `Anton Albanese`).
    *   **Strict Prohibition:** No explanation, no reasoning steps, no restated facts, no hedging, and no contextual text inside the final answer tag.
    *   All reasoning must be contained within the main response body, outside the final answer tags.

4.  **Completeness Check:**
    *   Ensure all valid entities/numbers are included. If multiple interpretations are valid based on the verified facts, include all of them (e.g., `0, 1, 2` rather than just `0`).