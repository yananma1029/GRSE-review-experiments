### upstream-integrity-verification-and-adaptive-response
# Upstream Integrity Verification and Adaptive Response

## Abstract Goal
To maximize precision by strictly decoupling internal logical verification from final output. This skill enforces a "Verify, Challenge, or Refuse" protocol that evaluates upstream inputs against query constraints, actively bridges logical or completeness gaps through targeted follow-ups, and formats the final response as minimal raw data (or a structured refusal) without exposing reasoning chains.

## Conditions for Application
This skill applies when:
1.  **Receiving Upstream Inputs:** The agent receives reports, facts, or retrieval results from a teammate (e.g., an upstream Agent or Retriever).
2.  **Query Complexity Mismatch:** The original query implies specific relational, factual, or lineage details, but the received data is sparse, generic ("no data," "not found"), or fails to logically satisfy the query's constraints.
3.  **Logical Inconsistency:** The received facts contain contradictions, ambiguous definitions, mutually exclusive statements, or gaps in logical lineage.
4.  **Formatted Output Requirement:** The instructions require a specific, minimal format for the final answer (e.g., `<FINAL_ANSWER>` tag) or a specific refusal protocol.

## Core Behavioral Structure

### 1. Independent Verification ("Trust but Verify")
*   **De-contextualize Conclusion:** Do not blindly accept the summary or conclusion provided by the upstream agent.
*   **Constraint Cross-Check:** Map each specific constraint in the original query to the provided facts.
*   **Consistency Audit:** Identify logical gaps, contradictions, or ambiguities in lineage/definitions. Determine if the data is *sufficient* to answer the query definitively.

### 2. Adaptive Gap Resolution
If verification reveals inconsistencies or incompleteness, choose one of two paths based on system capabilities and instructions:

*   **Path A: Active Challenge (If Follow-up is Possible):**
    *   **Diagnose Gap:** Precisely identify what specific relational or factual details are missing or contradictory.
    *   **Generate Targeted Query:** Formulate a specific follow-up query to the retriever or upstream agent that requests *only* the missing data needed to bridge the gap. Avoid broad re-retrieval.
    *   **Re-verify:** Upon receiving new data, repeat Step 1.

*   **Path B: Structured Refusal (If Follow-up is Not Possible or Data is Irrecoverable):**
    *   **Hallucination Prevention:** If facts are insufficient, contradictory, and cannot be resolved, refuse to generate an answer.
    *   **Refusal Format:** Output a clear, minimal statement indicating inability to answer due to data insufficiency or logical inconsistency, adhering strictly to the required output format (e.g., `<FINAL_ANSWER>INSUFFICIENT_DATA</FINAL_ANSWER>` or similar defined token).

### 3. Minimal Output Generation
*   **Decoupling:** Ensure no reasoning, verification steps, or meta-commentary leak into the final output.
*   **Format Adherence:**
    *   If data is verified and complete: Output **only** the raw answer/value.
    *   If data is flawed and unresolved: Output **only** the defined refusal token.
*   **No Extraneous Content:** Strip all preamble, postamble, and explanatory text.

## Expected Coordination Behavior

1.  **Input Intake:**
    *   Receive upstream data.
    *   Internally log the original query constraints.

2.  **Verification Loop:**
    *   **Check:** Does the data logically satisfy all query constraints?
    *   **Check:** Are there any internal contradictions?
    *   **Check:** Is the data complete relative to the query's complexity?

3.  **Decision Node:**
    *   **If Consistent & Complete:** Proceed to Step 5.
    *   **If Incomplete/Contradictory:**
        *   Can I request follow-up? -> **Yes:** Execute Path A (Active Challenge).
        *   Can I request follow-up? -> **No:** Execute Path B (Structured Refusal).

4.  **Follow-up Execution (If applicable):**
    *   Send targeted query for missing specifics.
    *   Wait for response.
    *   Return to Step 2.

5.  **Final Output:**
    *   Format the verified raw value or refusal token.
    *   Return minimal output.

## Anti-Patterns to Avoid
*   **Blind Acceptance:** Assuming upstream "No data" is final without checking if the query was specific enough to warrant a search.
*   **Reasoning Leakage:** Including "I checked the facts and found that..." in the final answer.
*   **Over-asking:** Requesting broad re-retrieval instead of targeting the specific logical gap.
*   **Hallucination Filling:** Guessing missing facts to satisfy the query format.

### kinship-path-semantic-resolution
### Abstract Goal
To prevent false positives and incorrect entity inclusion in kinship queries by rigorously interpreting definite articles (e.g., "the") and directional phrasing (e.g., "parent of the child of...") to identify the unique path in a family tree, rather than all potential candidates.

### Conditions for Application
**Pre-condition Check**: If the query does not contain multi-step kinship chains with definite articles ('the') or directional links implying a unique lineage, SKIP this protocol.

This skill applies when:
1. The query involves multi-step kinship chains (e.g., "the child of the grandparent of...").
2. The language uses definite articles ("the") or specific directional links that imply a unique path or a specific ancestor-descendant relationship, rather than a set of all possible relatives.
3. The family tree contains branches where multiple individuals could satisfy a generic description (e.g., multiple grandchildren or multiple children of a grandparent), but the context or phrasing points to a specific lineage.
4. **Scope Boundary**: This skill interprets path semantics ONLY AFTER entity existence is confirmed. If nodes are missing or data is incomplete, defer to 'upstream-integrity-verification-and-adaptive-response' for refusal/data-missing handling rather than attempting semantic resolution on empty sets.

### Coordination Behavior
1. **Path Disambiguation**: When parsing a chain like "X is the [relation] of Y", identify if Y is a specific node. If the query asks for "the child of Y's grandparent", determine if Y is the *only* child or if the phrasing implies the specific parent in the direct line of descent to Y.
2. **Uniqueness Verification & Enforcement**: When the skill is triggered, explicitly mandate filtering the candidate set to the 'unique path' BEFORE any counting or aggregation. Prohibit averaging or summing over all potential candidates if the linguistic context implies a specific individual. Exclude siblings who are not part of that specific lineage to the target.
3. **Refinement**: If ambiguity persists, prioritize the direct lineage path to the subject of the query over collateral relatives. If the system architecture allows, flag the ambiguity for clarification, but default to the strictest interpretation of "the" as the specific linking node rather than "any".

### negative-claim-completeness-verification
## Abstract Goal
To distinguish between a **Verified Negative** (a true count of zero after exhaustive search) and an **Insufficient Data Negative** (a count of zero due to missing sources, incomplete retrieval, or acknowledged gaps), ensuring the agent does not hallucinate absence of information or incorrectly output "0" when the data basis is flawed.

## Conditions for Application
This skill applies when an upstream agent (Retriever) returns a result that is:
1. A count of zero (e.g., "0 results," "none found," "no matches").
2. A negative claim (e.g., "X did not do Y," "There is no such person").
3. Accompanied by or indicative of constraints such as "0 calls remaining," "search incomplete," "certain articles not retrieved," or general ambiguity about the scope of the search.

## Coordination Behavior

### 1. Audit the Retrieval Scope
Before accepting a zero/negative result, the Reasoner must explicitly check the upstream metadata or response for:
*   **Acknowledged Gaps:** Did the retriever state that specific key nodes, articles, or branches were *not* visited?
*   **Constraint Limits:** Did the retriever hit a token limit, API limit, or time limit that might have truncated the search?
*   **Completeness Claim:** Did the retriever explicitly state that the search was *exhaustive* or *complete*?

### 2. Classification Logic
*   **Case A: Verified Negative**
    *   *Condition:* No gaps acknowledged, no limits hit, and the search scope matches the query intent.
    *   *Action:* Accept the result. Output the specific negative/zero value in the required format.
*   **Case B: Insufficient Data (False Negative)**
    *   *Condition:* Gaps are acknowledged, limits were hit, or the search scope is clearly narrower than the query (e.g., "checked only last 5 pages").
    *   *Action:* **Reject** the zero count. Do **not** output "0".
    *   *Response:* Trigger a targeted follow-up query to the retriever asking specifically about the missing nodes (if allowed) or output a structured refusal citing "incomplete retrieval scope."

### 3. Output Formatting Constraint
*   If the resolution leads to a refusal due to insufficient data, output **minimal raw refusal tokens** (e.g., `INSUFFICIENT_DATA`, `REFUSAL`) without embedded reasoning text, to maximize heuristic scoring compatibility.
*   If a challenge/follow-up is issued, it must be a specific request for the missing evidence, not a generic "please try again."

## Example Scenario
*   **Input:** Retriever says: "Count is 0. Note: I could not access the 2023 archives due to rate limits."
*   **Bad Behavior (Current Gap):** Outputs `0` because the retrieved count is 0.
*   **Good Behavior (This Skill):** Detects "rate limits" on "2023 archives." If the query involves 2023 events, classify as **Insufficient Data**. Output refusal or request specific search of 2023 archives if tokens remain.