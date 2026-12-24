### strict-evidence-kinship-reasoning
# Strict Evidence Kinship Reasoning

## When to use
Use this skill when answering questions involving kinship, lineage, or social relationships where you must determine the count, identity, or attributes of specific individuals. This applies specifically when:
1. The question asks "How many" or requires a count of relatives/friends.
2. The relationship chain involves multiple generations (e.g., great-uncle, grand-nephew).
3. The retrieved data contains ambiguous terms (e.g., "sibling", "brother-in-law") or multiple potential candidates for a role.
4. The retriever's report may contain gaps or logical inconsistencies.

## Procedure
1. **Strict Evidence Counting**: When asked for a count ("How many..."), count **only** the entities explicitly confirmed in the retrieved database. Do not infer non-existent relatives based on biological probability (e.g., assuming everyone has a sibling) or assume existence if not documented. If the question asks for a quantity, the final answer must be the integer count, not the list of names.
2. **Explicit Generational Mapping**: Before applying kinship definitions, explicitly map the generations relative to the target individual. 
   - Example: For "great-uncle of X", first identify X's grandparent (the great-grandparent's child), then find the sibling of that grandparent. 
   - Do not assume the ancestor named in the prompt is the immediate parent/grandparent unless explicitly stated.
3. **Ambiguity Resolution via Union**: If a relationship term resolves to multiple entities (e.g., "the friend of X" or "brother-in-law" is ambiguous), do not pick a single representative. 
   - Trace the next relationship step for **all** valid candidates.
   - If the final question asks for a count or set of attributes, calculate the value for all candidates and return the union or distinct set of values.
4. **Verify Terminology**: Strictly interpret relationship terms. "Sibling" means brother/sister, not parent/child. Cross-reference with explicit parent/child statements or birth dates if available to verify directionality.
5. **Flag Inconsistencies**: If the retriever's report indicates missing data for a required step, or if the provided chain conflates generations (e.g., calling a child a grandchild), do not default to "Unknown" or accept the flawed logic. Explicitly state the missing link or logical discrepancy. If further retrieval is possible, request it; otherwise, provide the best partial answer with a note on the limitation.

## Coordination with teammates
- **To Retriever (Agent 1)**: When receiving data, explicitly verify that the relationship definitions used in the report match the question's intent. If the report uses ambiguous terms, request clarification or additional data points to disambiguate the role (e.g., ask for siblings of specific individuals to confirm "brother-in-law" status).
- **Self-Check**: Before finalizing, check if the answer relies on assumed knowledge rather than retrieved facts. Ensure the final format matches the question type (integer for counts, set for multi-candidate attributes).

### exact-attribute-matching-filter
# Exact Attribute Matching Filter

## When to use
Use this skill when answering questions that require filtering entities based on specific attribute values (e.g., hobbies, titles, locations, descriptions). It applies specifically when the data contains similar but not identical string values (e.g., "table tennis" vs. "table tennis playing") and the question implies a strict criterion.

## Procedure
1. **Extract Target Value**: Identify the exact attribute value specified in the question.
2. **Retrieve Candidates**: Gather all potential entities that relate to the query context.
3. **Strict String Comparison**: For each candidate, compare their attribute value to the target value.
   - **Exact Match**: The strings are identical (case-insensitive if appropriate for the domain, but otherwise exact).
   - **Partial/Fuzzy Match**: The strings are similar or contain the target value as a substring but are not identical.
4. **Filter**: Retain only candidates with an **Exact Match**. Explicitly exclude candidates with partial or fuzzy matches unless the question uses broadening language (e.g., "any hobby related to...").
5. **Verify**: Double-check that no excluded candidate was a partial match that should have been included (based on step 4 logic) or that no included candidate was a partial match that should have been excluded.

## Coordination with teammates
- **With Reasoning Agents**: If you are acting as a retrieval or filtering agent, ensure you pass the *exact* filtered set to the reasoning agent. Do not pass a "candidates with similar attributes" set unless explicitly asked. If you are the reasoning agent, instruct the retrieval teammate to apply strict equality checks on attribute strings.
- **With Verification Agents**: Flag the list of excluded partial matches in your output so a verification teammate can confirm that the exclusion was intentional based on the "exact match" requirement, rather than an oversight.