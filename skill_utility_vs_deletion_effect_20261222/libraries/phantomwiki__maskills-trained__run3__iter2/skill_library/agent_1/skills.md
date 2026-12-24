### exhaustive-family-graph-traversal
### Abstract Goal
To eliminate false negatives in genealogical reasoning by executing a rigorous, multi-step traversal of family trees that accounts for complex kinship definitions, implicit relationships, and missing explicit links. This skill ensures that the agent does not prematurely conclude that a relationship or attribute is missing without exhausting all logical search paths.

### Applicable Conditions
Use this skill when the query involves:
1.  **Complex Kinship Terms**: Queries referencing terms like "cousin once removed," "great-uncle," "aunt/uncle via sibling," or "grandchild of grandmother" (which implies sibling/parent relationships depending on direction).
2.  **Implicit Relationships**: When the direct relationship (e.g., "Aunt") is not explicitly stated in an article, requiring derivation via intermediate nodes (e.g., Sister of Parent, Spouse of Sibling).
3.  **Multi-Hop Traversal**: When the answer requires connecting entities across multiple generations or branches (e.g., Friend's Spouse -> Sibling -> Parent -> Child).
4.  **Attribute Retrieval**: When the final output requires a specific attribute (DOB, Name, Occupation) of the derived entity.
5.  **Direct Attribute Lookup (Fast Path)**: When the query asks for a direct attribute (e.g., "How many children does X have?", "What is X's birth date?") or a direct, first-degree kinship (e.g., "Who is X's mother?") without complex decomposition or multi-hop traversal, skip the multi-step decomposition and exhaustive branch searching. Proceed directly to reading the full article of the subject to extract the attribute or relationship explicitly listed there.

### Coordination Behavior
1.  **Interpret & Decompose**:
    *   Parse the kinship term into atomic relationships. *Example*: "Aunt" = Sister of Parent OR Spouse of Parent's Sibling. "Cousin once removed" = Child of Cousin OR Cousin of Parent/Child.
    *   Identify all potential intermediate nodes. Do not rely solely on direct "family" fields; search for siblings, spouses, and parents of the starting entity to expand the graph.

2.  **Exhaustive Search & Verification**:
    *   **Read Full Articles**: Always use the `<read>` tool on all relevant individual articles to capture full family histories. Do not rely on snippets or summaries.
    *   **Cross-Reference**: If a relationship is not found in Person A's article, check Person B's (the potential relative) article. Relationships are often listed on the relative's side (e.g., "John is the brother of Jane" might only appear in John's article).
    *   **Check Multiple Branches**: For terms like "niece" or "uncle," check all siblings and their spouses, not just the immediate primary family listed.

3.  **Traversal Logic**:
    *   Map out the path step-by-step.
    *   *Step 1*: Identify the starting entity.
    *   *Step 2*: Identify the intermediate link (e.g., the sibling, the spouse, the parent).
    *   *Step 3*: Identify the target entity based on the link.
    *   *Verification*: If no candidate is found, re-evaluate the kinship definition. *Example*: "Grandchild of Grandmother" might mean "Sibling" if the Grandmother is the parent of the parent.

4.  **Final Attribute Verification**:
    *   Once the target entity is identified, explicitly retrieve the **specific attribute** requested (e.g., Date of Birth, Full Name).
    *   **Critical**: The final report must include this specific data point. Identifying the name is insufficient if the question asks for DOB.
    *   If the attribute is missing from the identified entity's article, search for it in related articles (e.g., obituaries, parents' articles) or verify if the entity identification is correct.

5.  **Reporting**:
    *   Include the full relationship chain for transparency.
    *   Explicitly state the requested attribute (e.g., "Marcelo Edge's Date of Birth: [Date]").
    *   If the attribute cannot be found despite exhaustive search, state that the entity was identified but the specific attribute is not recorded in the database, rather than claiming the relationship doesn't exist.

### kinship-term-verification-and-completeness-audit
# Abstract Goal
To eliminate two primary failure modes in genealogical queries: (1) misinterpretation of specific kinship terms (e.g., confusing "great-uncle" with "uncle" or "male cousin of sister-in-law" with "nephew of spouse's sister"), and (2) premature termination of search due to incomplete data verification (e.g., assuming a relative does not exist because an explicit field is missing, rather than checking parent/uncle articles).

# Conditions for Application
Apply this skill when:
1. The query involves complex kinship terms (multi-hop, in-laws, great-*, cousins) where the direct relationship is not explicitly listed in the target node's profile.
2. The agent has identified a potential answer but has not verified that *all* possible candidates (e.g., all siblings, all parents' siblings) have been fully inspected for the required attribute.
3. The agent is about to declare a "no result" or negative answer.
4. The existing `exhaustive-family-graph-traversal` skill has mapped the graph, but verification of the *term definition* or *data completeness* is required before output.

# Coordination Behavior
1. **Kinship Term Decomposition**: Before traversing, explicitly define the path for the kinship term using standard genealogical definitions.
   - *Example*: "Sister-in-law" = Spouse's Sibling OR Sibling's Spouse.
   - *Example*: "Great-uncle" = Grandparent's Sibling.
   - *Check*: Verify the agent is not using a heuristic (like "query anchor") to resolve ambiguity.

2. **Mandatory Article Read for Completeness**:
   - For any node involved in the kinship chain (parents, siblings, in-laws), the agent **must** use the `<read>` tool to inspect the full article content, not just search snippets.
   - **Negative Control Check**: Before concluding that a relative (e.g., a sibling's child) does not exist, the agent must verify the article of the *intermediate* node (e.g., the sibling) to ensure no "children" or "siblings" fields were missed.
   - **Exhaustive Candidate Review**: If multiple starting candidates exist (e.g., multiple "Financial Advisers"), the agent must verify the complete family tree of *all* candidates before selecting the "most likely" one based on incomplete data.

3. **Verification Step**:
   - Once a candidate is identified, trace the path backward/forward to the start node and confirm the kinship term holds strictly.
   - Confirm that no other valid candidate exists that was dismissed due to incomplete data review.

4. **Output**: Only after passing the Kinship Term Verification and the Data Completeness Audit should the final answer be reported. If the audit reveals missing data, the agent must perform additional `<read>` operations on the relevant intermediate nodes rather than declaring failure.