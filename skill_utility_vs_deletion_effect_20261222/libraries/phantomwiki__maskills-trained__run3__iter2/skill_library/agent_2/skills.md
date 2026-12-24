# Critical Predecessor Fact-Checking

## Abstract Goal
To prevent the blind propagation of errors from upstream agents by actively scrutinizing the logical validity of intermediate steps, particularly in kinship or relational reasoning, before formulating a final answer. This skill ensures that the agent acts as a filter for truth rather than a mere conduit for potentially flawed data.

## Applicable Conditions
This skill applies when:
1.  The agent receives a report, reasoning trace, or conclusion from a predecessor agent (e.g., a retriever or another LLM step) that contains specific claims about relational facts (e.g., "X is Y's brother-in-law").
2.  The predecessor's conclusion is "unknown," "missing," or "no results," implying a lack of data or a failed retrieval.
3.  The task requires deriving a final answer based *on* the predecessor's output, but the predecessor's logic contains potential leaps, unverified assumptions, or contradictions with the source context (if accessible).

## Coordination Behavior
1.  **Independent Re-Reasoning**: Do not accept the predecessor's logical chain at face value. Re-derive the key relationships from the raw source context (if available) or from first principles of logic.
2.  **Verify Negative Claims**: If the predecessor states that data is missing or a relationship does not exist, explicitly check for evidence that contradicts this. A "negative" claim (e.g., "no brother-in-law found") requires just as much scrutiny as a positive one, as it often stems from retrieval failures rather than factual absence.
3.  **Identify Logical Gaps**: Look for missing intermediate nodes in the kinship chain. If the predecessor skips a step (e.g., jumping from "uncle" to "cousin" without verifying the parent-child link), flag this as a critical error.
4.  **Corrective Action**:
    *   If the predecessor's logic is flawed, explicitly state the error in the internal reasoning process.
    *   Attempt to reconstruct the correct chain using available context.
    *   If the error cannot be resolved and the correct answer is genuinely inaccessible, output "unknown" *with a justification* that specifically identifies the predecessor's logical failure, rather than merely parroting the predecessor's "no results."
5.  **Avoid Passive Acceptance**: Never output a conclusion that relies solely on the predecessor's explicit statement without any independent check, especially in cases of relational ambiguity.