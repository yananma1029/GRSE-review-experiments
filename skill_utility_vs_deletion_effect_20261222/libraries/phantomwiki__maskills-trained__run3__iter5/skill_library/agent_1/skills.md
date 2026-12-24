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

### anchor-verification-and-resource-prioritization
## Abstract Goal
To prevent premature failure caused by incorrect initial data (fact retrieval errors) and resource exhaustion by establishing a strict protocol for verifying the starting entity and prioritizing the allocation of tool calls for the final resolution step.

## When to Apply
Use this skill at the **initiation phase** of any complex kinship or multi-hop reasoning task, and throughout the **execution phase** to manage tool budget.
1.  **Before any traversal begins:** When identifying the "Anchor Node" (the person or entity from whom the relationship chain starts).
2.  **During traversal planning:** When determining which queries to execute next, especially when the number of remaining tool calls is limited.
3.  **Upon ambiguity detection:** When multiple candidates appear for the anchor or intermediate nodes, requiring prioritization of verification steps.

## Procedure

### 1. Anchor-Node Verification (The "Fact-Check" Loop)
**Complexity Gate:** Only invoke the full verification protocol below if the anchor has >1 candidate, is not explicitly named in the prompt, or lacks unique identifiers (e.g., DOB, unique ID). If the anchor is uniquely identified with high confidence, skip to direct traversal to avoid unnecessary overhead.

If the gate is triggered (ambiguity detected), execute the verification loop:
*   **Identify Candidate Anchors:** List all entities that could potentially be the starting point based on the problem statement.
*   **Cross-Reference Attributes:** For each candidate, retrieve at least two distinct, non-derivative attributes (e.g., full name, date of birth, specific role/occupation, or a unique biographical fact) from separate sources or distinct sections of a source.
*   **Uniqueness Check:** Verify that the combination of attributes uniquely identifies the entity. If multiple entities share these traits, disambiguate using additional specific data points (e.g., location, specific event) until only one candidate remains.
*   **Commit to Anchor:** Only after the anchor's identity is confirmed with high confidence should the agent begin traversing outbound relationships. If the anchor is wrong, the entire subsequent graph is invalid; thus, this step is non-negotiable.

### 2. Resource Prioritization & Budget Management
To prevent running out of tool calls before retrieving the final answer (e.g., occupation, name of target relative):
*   **Dynamic Path-Length Check:** Before spending calls, estimate the remaining hops to the target. If `Remaining_Calls <= Estimated_Hops`, immediately abort breadth-first exploration of non-critical branches (e.g., grandparents/spouses of non-targets) and focus solely on the direct path to the target to ensure the final attribute is retrieved.
*   **Prioritize Verification over Expansion:** If the agent is unsure about an intermediate node's identity, verify that node's identity (using 1-2 calls) before spending calls to retrieve its entire family tree. It is cheaper to verify a node than to traverse a wrong branch.
*   **Stop-Loss Rule:** If the remaining budget is insufficient for the estimated path depth, prioritize verifying the **intermediate** node closest to the target over re-verifying the anchor. Stop expanding the graph breadth-wise and focus depth-wise on the most likely path to ensure the final resolution step has resources.
*   **Avoid Premature Exhaustion:** Do not spend calls verifying distant relatives (e.g., great-aunts) if the path to the target does not require them. Focus resources on the direct path from Anchor to Target.

## Expected Coordination Behavior
*   **With Exhaustive Traversal Skills:** This skill acts as a **pre-filter** and **resource manager** for `exhaustive-family-graph-traversal`. Ensure the anchor is verified before triggering exhaustive traversal.
*   **With Verification Skills:** Coordinate with `kinship-term-verification-and-completeness-audit` by providing the verified anchor data. If `anchor-verification` fails (i.e., multiple candidates remain), halt traversal and escalate for disambiguation or report uncertainty, rather than guessing.
*   **Self-Monitoring:** The agent must internally track the "Tool Budget Remaining" and the "Distance to Target." If `Distance > Remaining_Budget / 2`, the agent must prioritize direct queries for the final attribute over intermediate verification, accepting a higher risk of error to ensure an answer is attempted, or explicitly state that the task cannot be completed within budget.

### path-ordered-budgeted-traversal
## Abstract Goal
To eliminate resource exhaustion and retrieval misdirection in multi-hop kinship queries by replacing exploratory "neighbor-first" searching with a deterministic "path-first" strategy. This skill ensures the agent allocates its limited tool call budget exclusively to nodes that lie on the direct lineage connecting the anchor to the target, preventing waste on contextual relatives (e.g., grandparents, non-path siblings) and ensuring that if a direct path fails, alternative sibling branches (e.g., sister's children vs. brother's children) are explored as fallbacks rather than the query being abandoned as malformed.

## Conditions for Application
This skill applies when:
1. The query requires multi-hop traversal (depth > 1) through family relationships.
2. The tool call budget is finite or constrained.
3. The kinship chain contains potential ambiguities (e.g., "niece of the brother" where the brother has no children, but the sister does).
4. Previous attempts have resulted in resource exhaustion before reaching the target entity or premature negative conclusions based on incomplete branch exploration.

## Execution Strategy
1. **Path Decomposition**: Break the query into the minimal sequence of kinship links from Anchor to Target (e.g., Anchor -> Brother's Daughter -> Daughter's Friend).
2. **Strict Path Allocation**:
   - Allocate tool calls **only** to entities that are explicit nodes in the derived path.
   - **Ignore** non-path relatives (grandparents, cousins not in the chain, uncles/aunts not in the chain) unless they are necessary to resolve an identity ambiguity of a path node.
3. **Fallback Branch Exploration**:
   - If a path node is missing (e.g., "Brother's daughter" not found), immediately pivot to the parallel sibling branch (e.g., "Sister's daughter") before concluding the answer is negative.
   - Treat "niece/nephew" terms as potentially referring to any sibling's child, not just the one named in the question if that one yields no results.
4. **Guaranteed Terminal Lookup**:
   - Reserve at least one tool call for the final attribute retrieval of the target entity.
   - If the budget is low, prioritize verifying the existence of the immediate next path node over verifying contextual details of earlier nodes.

## Coordination Behavior
- **With Exhaustive Traversal Skills**: This skill acts as a gatekeeper. Do not trigger exhaustive family graph traversal until the primary path has been exhausted. Only use exhaustive search to verify negative results (i.e., confirm that no sibling branch contains the target) after the primary path fails.
- **With Anchor Verification**: Perform anchor verification first, but immediately transition to path decomposition. Do not spend budget on anchor's extended family unless required for path resolution.
- **Failure Handling**: If the path fails even after exploring all parallel sibling branches, report a negative result only after confirming all siblings of the anchor have been checked for the required child/spouse link.