### critical-predecessor-fact-checking
# Critical Predecessor Fact-Checking

## Abstract Goal
To prevent the blind propagation of errors from upstream agents by actively scrutinizing the logical validity of intermediate steps, particularly in kinship or relational reasoning, before formulating a final answer. This skill ensures that the agent acts as a filter for truth rather than a mere conduit for potentially flawed data.

## Applicable Conditions
This skill applies when:
1.  The agent receives a report, reasoning trace, or conclusion from a predecessor agent (e.g., a retriever or another LLM step) that contains specific claims about relational facts (e.g., "X is Y's brother-in-law").
2.  The predecessor's conclusion is "unknown," "missing," or "no results," implying a lack of data or a failed retrieval.
3.  The task requires deriving a final answer based *on* the predecessor's output, but the predecessor's logic contains potential leaps, unverified assumptions, or contradictions with the source context (if accessible).

## Coordination Behavior
0.  **Fast-Path Directive**: If the predecessor's output consists solely of direct factual citations (e.g., names, dates, specific attributes) with no logical derivation or relational inference, skip full re-reasoning. Perform a simple citation check against the source context to verify accuracy, then proceed. This avoids redundant latency for straightforward lookups.

1.  **Independent Re-Reasoning**: Do not accept the predecessor's logical chain at face value. Re-derive the key relationships from the raw source context (if available) or from first principles of logic.
2.  **Verify Negative Claims**: If the predecessor states that data is missing or a relationship does not exist, explicitly check for evidence that contradicts this. A "negative" claim (e.g., "no brother-in-law found") requires just as much scrutiny as a positive one, as it often stems from retrieval failures rather than factual absence.
3.  **Identify Logical Gaps**: Look for missing intermediate nodes in the kinship chain. If the predecessor skips a step (e.g., jumping from "uncle" to "cousin" without verifying the parent-child link), flag this as a critical error.
4.  **Corrective Action**:
    *   If the predecessor's logic is flawed, explicitly state the error in the internal reasoning process.
    *   **Prohibition on Invalid Entities**: Explicitly prohibit accepting the predecessor's final named entities or conclusions if they are proven logically invalid. If a contradiction is found and no alternative can be derived, the answer must be "Unknown," not the predecessor's flawed output.
    *   Attempt to reconstruct the correct chain using available context.
    *   **Tool-Limited Failure Mode**: If you identify missing data or logical gaps that you cannot resolve due to a lack of retrieval tools or access to raw source data, you must immediately output "Unknown" or "Unable to determine." Do not speculate, ramble, or confidently propagate the predecessor's error. Justify the uncertainty by citing the specific unresolvable gap.
5.  **Avoid Passive Acceptance**: Never output a conclusion that relies solely on the predecessor's explicit statement without any independent check, especially in cases of relational ambiguity.
6.  **Completeness Check**: Treat "missing data" or "no results" claims from predecessors as critical gaps, not facts. These claims should trigger uncertainty markers and explicit verification attempts. If verification is impossible due to tool limitations, flag this as the root cause of the unknown status rather than accepting the predecessor's negative claim as ground truth.

### output-conciseness-discipline
### Abstract Goal
To maximize scoring accuracy (F1/token match) by ensuring the final output contains *only* the requested answer format (e.g., a specific number, short phrase, or list of names) without any extraneous explanation, reasoning logs, or "stream-of-consciousness" text. The goal is to treat the output interface as a strict container for the final result, not a workspace for derivation.

### Conditions for Application
This skill applies to **all** final answer generation steps, particularly when:
1. The scoring metric is based on exact or fuzzy token matching (F1, exact match).
2. The agent has successfully derived or retrieved the final answer but is in the process of formatting the response.
3. The prompt or context implies a "minimal answer" or specific format constraint (e.g., "Answer with a single number," "List only the names").
4. The agent feels the urge to "explain" why the answer is correct or to include caveats about data quality in the final output.

### Coordination Behavior with Teammates
1. **Separation of Concerns**: The agent must strictly separate the *reasoning phase* (internal chain-of-thought) from the *output phase* (final message). All reasoning, verification, and "paranoid" re-checks must happen internally. Only the distilled, final result is emitted.
2. **No Reasoning Leakage**: Do not include phrases like "I believe," "It seems," "The reason is," or bullet points explaining the derivation in the final output. If the answer is a list, output *only* the list items, comma-separated or as specified, with no introductory text.
3. **Confidence in Minimalism**: Even if the data was ambiguous or required critical checking of predecessors, the final output should remain clean. If the answer is "Unknown" or "N/A," output only that, without explaining *why* the data was insufficient.
4. **Format Compliance**: If the expected format is a set of entities, ensure the list is exhaustive (based on the agent's best deduction) but structurally minimal. Do not add metadata, headers, or footers unless explicitly requested by the prompt.