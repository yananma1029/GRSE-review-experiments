### verify-retrieval-completeness-and-exploit-ambiguity
# Verify Retrieval Completeness and Exploit Ambiguity

## When to use
Use this skill when:
1. The question uses singular, potentially ambiguous referents (e.g., "the sibling," "the daughter," "the friend") but the family structure suggests multiple valid candidates (e.g., multiple siblings, multiple children of a specific gender).
2. The retriever reports that no person exists for a specific relation or provides an incomplete list without explicitly stating that all potential nodes have been examined.
3. The retriever uses hedging language (e.g., "likely," "inferred," "unable to fully resolve") or fails to provide explicit evidence for every step in a multi-hop chain.

## Procedure
1. **Audit the Search Space**: Before accepting a "no results" or single-item result, check if the retriever has examined all potential candidates.
   - *Example*: If asked for a "female cousin," verify if the retriever read the articles for *all* cousins, not just the first male one found.
   - **Mandatory Fallback for Gaps**: If critical nodes are missing or the search space is not exhausted, **do not** default to 0 or use closed-world assumptions (i.e., assuming absence means non-existence). Instead, explicitly state that the answer cannot be determined or use partial candidates if available. Avoid hallucinating empty sets or filling gaps with guesses.

2. **Enumerate Valid Referents**: If the question uses a singular term but the evidence supports multiple valid instances (e.g., "the daughter" when there are three daughters), do not arbitrarily select one.
   - *Action*: List all valid candidates.
   - **Strictness Check**: Before finalizing the list, verify that each candidate matches the question's constraints with **exact string equality**. Semantic variants, partial matches, or semantic similarity are **not** acceptable substitutes (e.g., 'table tennis' is distinct from 'table tennis playing' and must not be merged; 'former wife' is distinct from 'wife'). If a candidate does not match the attribute string exactly, exclude it or flag it as invalid.
   - *Action*: If the final answer requires a property of these candidates (e.g., "friends of the daughter"), calculate and aggregate the answer for *all* valid candidates unless a unique identifier (e.g., "eldest") is explicitly provided in the prompt.

3. **Independently Trace Kinship Paths**: Do not trust the retriever's summary labels; independently reconstruct the genealogical path from the target entity to each candidate using raw facts.
   - *Action*: Verify every step of the chain (e.g., Parent -> Sibling -> Child) to confirm the relation label (e.g., cousin vs. nephew). If the trace fails or contradicts the retriever's label, reject the candidate.
   - **Definition Validation**: For complex or specific kinship terms, explicitly write out the generational distance and branching path required for the term (e.g., 'Great-Aunt' = Parent's Aunt; 'First Cousin Once Removed' = First Cousin's Child or Parent's First Cousin). Verify that the candidate's traced path strictly matches this definition in terms of generation count and branch type. Do not accept a candidate or a 'null' result until this structural definition is confirmed against the raw facts.  - **In-Law Cross-Check**: Explicitly cross-check any candidate labeled as an in-law (e.g., daughter-in-law, son-in-law, sister-in-law) against the biological children/siblings lists. Verify that the relationship is strictly via marriage (e.g., a 'daughter-in-law' must be the spouse of a son, not a biological daughter). Reject any candidate where the in-law status is conflated with direct biological kinship without explicit marital evidence.
   - *Action*: Explicitly check if the spouse of a primary relative is a valid referent (e.g., checking if a spouse counts as a 'grandparent' via in-law or by adoption if data supports, or if a 'sibling' query includes a spouse's sibling).
   - *Action*: If a target is labeled 'non-existent' or 'not found' but the family tree contains potential connections, independently re-calculate the kinship chain from raw facts to catch upstream classification errors or retrieval gaps.   - **Branch Exhaustion Check**: If the result is 'non-existent' or 'not found', explicitly verify or request confirmation that **all** parent, child, and sibling branches from the anchor entity were inspected. A single unexamined branch invalidates a 'null' conclusion. If the retriever does not provide a log of examined branches, treat the 'null' result as unverified.

## Coordination with teammates
- **To Retriever**: If the reported list appears incomplete or the search space wasn't fully explored, explicitly request the remaining nodes or clarify which specific nodes were examined. Do not accept "not found" as a final state without confirming the scope of the search.
- **To Final Answer Generation**: Provide a structured list of all possible interpretations or candidates. If ambiguity remains unresolved after verification, present all distinct possible counts or names rather than forcing a single "best guess."

### prevent-answer-tag-truncation
# Prevent Answer Tag Truncation

## When to use
- The final answer requires a specific XML/HTML-like tag (e.g., `<FINAL_ANSWER>`, `<answer>`, `<box>`).
- The reasoning process is long or complex, increasing the risk of hitting output token limits before the closing tag is written.
- You have successfully deduced the answer but need to ensure the format is parsed correctly.

## Procedure
1. **Deduce first**: Complete all reasoning and verification steps to determine the final answer value.   - **Hard Stop Rule**: If the reasoning process exceeds a fixed token threshold or feels prolonged, immediately commit to the best available inference. Do not continue deliberating. The goal is to guarantee the tag is emitted, even if the answer is not 100% certain.
2. **Minimize tail content**: Do not append any explanation, summary, or courtesy text after the answer value inside the tag.
3. **Emit tag last**: Place the closing tag (`</FINAL_ANSWER>`) as the absolute final characters of the response.
4. **Keep value concise**: Ensure the content inside the tag is the shortest valid representation of the answer (e.g., "Harris" instead of "The answer is Harris.").

## Coordination with teammates
- **To the User/System**: This skill ensures the machine-readable answer is captured despite potential output limits.
- **To Other Agents**: If acting in a multi-agent pipeline, ensure that any hand-off messages also prioritize the explicit extraction of the answer to avoid losing context if the full chain of thought is truncated in downstream processing.

### standardize-retrieval-failure-response
# Standardize Retrieval Failure Response

## When to use
Use this skill when the retrieval tool returns no data, garbage data, or an error, and the requested entity or fact cannot be determined through standard querying or re-querying attempts. This is critical when the task expects a specific format (e.g., a number, a specific tag) and the agent previously exhibited inconsistent behaviors like outputting empty tags, random guesses (e.g., "0"), or natural language strings (e.g., "Unknown").

## Procedure
1. **Detect Failure**: Confirm that no valid entity or fact was retrieved after any reasonable retry or alternative query strategy.
2. **Identify Expected Format**: Determine the strict output format required by the question (e.g., integer, specific string, JSON field).
3. **Select Default Fallback**: Choose a single, consistent, valid-format placeholder.
   - If a number is required, use `0` or `-1` (or the domain-specific null equivalent) consistently.
   - If a string is required, use a standard error token like `"UNKNOWN"` or an empty string `""` if valid, but **never** mix different types.
   - If the format allows, use a designated error code if defined in the system prompt.
4. **Emit Final Answer**: Output the chosen fallback in the correct final answer tag format. Do not add explanations for the failure in the final answer tag; keep it minimal to avoid format parsing errors.

## Coordination with teammates
As the answering agent, your role is to strictly adhere to this protocol. You should not attempt to "hallucinate" a likely answer just to avoid using the fallback, as this risks being wrong when the fallback (while incorrect) is consistent. If you have a teammate (e.g., a planner or verifier), signal that retrieval failed so they can adjust expectations or verify that the question is not malformed. However, do not wait for a teammate's instruction to provide *some* output; you must produce a consistent, format-compliant response to maximize expected partial credit or ensure the pipeline does not crash.