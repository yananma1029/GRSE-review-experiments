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
   - *Action*: If the search space is not exhausted, flag the answer as uncertain or request further retrieval if possible. Do not default to 0 or 1 without proof of exhaustion.

2. **Enumerate Valid Referents**: If the question uses a singular term but the evidence supports multiple valid instances (e.g., "the daughter" when there are three daughters), do not arbitrarily select one.
   - *Action*: List all valid candidates.
   - *Action*: If the final answer requires a property of these candidates (e.g., "friends of the daughter"), calculate and aggregate the answer for *all* valid candidates unless a unique identifier (e.g., "eldest") is explicitly provided in the prompt.

3. **Independently Trace Kinship Paths**: Do not trust the retriever's summary labels; independently reconstruct the genealogical path from the target entity to each candidate using raw facts.
   - *Action*: Verify every step of the chain (e.g., Parent -> Sibling -> Child) to confirm the relation label (e.g., cousin vs. nephew). If the trace fails or contradicts the retriever's label, reject the candidate.
   - *Action*: Explicitly check if the spouse of a primary relative is a valid referent (e.g., checking if a spouse counts as a 'grandparent' via in-law or by adoption if data supports, or if a 'sibling' query includes a spouse's sibling).
   - *Action*: If a target is labeled 'non-existent' or 'not found' but the family tree contains potential connections, independently re-calculate the kinship chain from raw facts to catch upstream classification errors or retrieval gaps.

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
1. **Deduce first**: Complete all reasoning and verification steps to determine the final answer value.
2. **Minimize tail content**: Do not append any explanation, summary, or courtesy text after the answer value inside the tag.
3. **Emit tag last**: Place the closing tag (`</FINAL_ANSWER>`) as the absolute final characters of the response.
4. **Keep value concise**: Ensure the content inside the tag is the shortest valid representation of the answer (e.g., "Harris" instead of "The answer is Harris.").

## Coordination with teammates
- **To the User/System**: This skill ensures the machine-readable answer is captured despite potential output limits.
- **To Other Agents**: If acting in a multi-agent pipeline, ensure that any hand-off messages also prioritize the explicit extraction of the answer to avoid losing context if the full chain of thought is truncated in downstream processing.