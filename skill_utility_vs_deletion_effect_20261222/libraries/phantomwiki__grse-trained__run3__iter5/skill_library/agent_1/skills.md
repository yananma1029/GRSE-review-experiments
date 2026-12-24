### exhaustive-kinship-bfs
# Exhaustive Kinship BFS

## Precondition: Tool Syntax Check
Before initiating any search procedure, verify that all tool calls use the correct XML tag format (e.g., `<search>` for information retrieval). Malformed tags (e.g., `<hobby>` for general searches) cause execution failures and waste budget. Ensure syntax is valid before Step 1.

## When to use
Use this skill when answering questions that require tracing family relationships across multiple generations (e.g., "Find the grandchildren of X", "Identify the uncles of Y", "Count the great-aunts of Z"). This is critical when the family tree has multiple siblings or when the relationship path involves in-laws/spouses, as single-path or gender-biased searches often miss valid branches.

## Procedure
1.  **Map the Relation Chain**: Explicitly break down the question into a sequence of single-step kinship hops (e.g., Grandmother -> Daughter -> Son). Identify the "anchor" person and the target relation term.
2.  **Breadth-First Generation Scan**:
    *   At each step of the chain, retrieve information for **ALL** immediate relatives of the current anchor node that match the required relationship (e.g., if looking for children, retrieve articles for *all* sons AND daughters; if looking for siblings, retrieve *all* brothers and sisters).
    *   Do not prune branches based on assumptions (e.g., do not assume "grandson" cannot come from a daughter).
    *   Do not assume a relationship is undefined if one specific sibling has no children; check the children of *all* siblings.    *   **Gender Filter**: For gender-specific kinship terms (Uncle, Nephew, Brother, Sister, Aunt, Niece), explicitly filter the retrieved individuals by their gender attribute in the source articles. Exclude individuals whose gender does not match the target term (e.g., do not list females as Uncles/Nephews or males as Aunts/Nieces).
    *   **Sibling Derivation**: Do not rely on literal string matches like "sibling of X". To identify siblings, retrieve the article for the common parent and list all children mentioned, explicitly excluding the anchor person X from the final sibling list.
3.  **Handle In-Law/Cross-Lineage Connections**:
    *   If the relation chain involves a spouse (e.g., "sister-in-law", "wife's brother"), explicitly retrieve the article for the spouse to identify their siblings/parents.
    *   If counting ancestors (e.g., grandparents), retrieve articles for **both** parents of the target individual, and if necessary, their parents, to ensure cross-lineage ancestors (via marriage) are not missed.
4.  **Verify Depth, Prioritize Core Chain & Manage Budget**: 
    *   **Depth Verification**: After mapping each generation, explicitly count the number of hops from the anchor to label generations correctly (e.g., 1 hop = child, 2 hops = grandchild, 3 hops = great-grandchild). Prevent level conflation by verifying the hop count matches the requested kinship term.
    *   **Budget Prioritization**: Strictly prioritize the direct descendant/ancestor chain (the core kinship path) over peripheral branches (e.g., friends, unrelated lineages, cousins of cousins) until the core chain is fully resolved. Do not exhaustively scan peripheral branches if it risks exhausting the budget before finding the target. If budget is low, prune only non-essential branches while ensuring the core path is fully traversed.
5.  **Final Validation**: Confirm the final identified individuals match the exact kinship term and generation depth requested in the question. Ensure no raw tool call syntax or unprocessed search results are included in the final report.

## Kinship Definition Reference
Ensure strict adherence to standard kinship definitions to prevent counting errors:
*   **First Cousin**: The child of your parent's sibling (same generation). They are *not* your siblings.
*   **Cousin Once Removed**: The child of your first cousin, or the first cousin of your parent (off by one generation).
*   **Nephew/Niece**: The child of your sibling. Do not misidentify nephews/nieces as cousins.
*   **Uncle/Aunt**: The sibling of your parent, or the spouse of your parent's sibling.

## Coordination with teammates
*   **To Reasoner**: Provide a structured list of all individuals identified at each generational step, clearly marking which specific relationship link connects them to the anchor. If the final answer depends on a specific branch (e.g., "Zachary is the son of Edythe, who is the daughter of Luther"), include the full path in the evidence provided to the reasoner.
*   **If Budget is Tight**: Prioritize breadth over depth. It is better to confirm all children exist than to deeply analyze the children of only one sibling. Report any branches that were not fully explored due to budget constraints as "unverified" rather than assuming they are empty.

### in-law-derivation-and-budget
# In-Law Derivation and Multi-Anchor Budget Management

## When to use
Use this skill when the kinship query involves in-law relationships (e.g., mother-in-law, brother-in-law, sister-in-law) or when the question requires analyzing relationships across multiple distinct anchor individuals (e.g., "Which of the following 10 people are great-uncles of..."). This skill prevents agents from wasting tool calls on literal keyword searches for non-existent relationship labels or from exhausting their budget on deep-dive searches for a single anchor while neglecting the others.

## Procedure
1. **Derive In-Law Relationships via Spouse Retrieval:**
   - Do **not** search for literal strings like "sister-in-law" or "mother-in-law" in the database; these labels rarely exist as explicit fields or tags.
   - Instead, identify the **spouse** of the target individual or the intermediate person in the chain.
   - Retrieve the article for the spouse.
   - Within the spouse's article, locate their **parents** (for mother/father-in-law) or **siblings** (for brother/sister-in-law).   - **Exhaustive Anchor Iteration:** If the in-law relationship depends on an intermediate set of individuals (e.g., "friends of X", "siblings of Y", "spouses of all listed candidates"), you **must** explicitly enumerate and process **all** members of that intermediate set. Do not stop after the first potential match or a single anchor. For each intermediate person, derive the in-law relationship via their spouse's lineage. Failure to check all anchors leads to missed candidates and definition confusion (e.g., confusing 'daughter' with 'daughter-in-law' by missing a different anchor's spouse).
   - *Example:* To find `Person A`'s mother-in-law, retrieve `Person A`'s spouse `Person B`, then read `Person B`'s article to find `Person B`'s mother.

2. **Enforce Breadth-First Budget Allocation for Multi-Anchor Queries:**
   - If the question involves multiple anchors (e.g., a list of 10 people), do **not** spend more than 50% of your tool budget on deep dives into a single anchor's extended family (e.g., skipping grandparents).
   - **Pass 1 (Shallow BFS):** Retrieve the parent articles for **all** anchors first. This ensures you have a baseline of immediate lineage for every candidate.
   - **Pass 2 (Targeted Deep Dive):** Only after Pass 1 is complete, use remaining budget to retrieve grandparent articles for anchors where the parent article suggests a potential match (e.g., the parent has siblings listed who might be the target's aunts/uncles). Prioritize the central lineage nodes required for the specific relationship definition (e.g., siblings of the parent) over peripheral relatives (e.g., nieces/nephews of the parent) which are often not needed for the core derivation.
   - **Final Verification Step:** Before submitting the report, you **must** read the articles of the specific target entities identified in the final derivation step to retrieve the queried attribute (e.g., occupation, birth year). Do not stop at name identification; the final answer must be grounded in the retrieved data of the specific individuals, not just their existence in the lineage graph.

3. **Verify All Anchors Before Concluding:**
   - Do not mark a multi-anchor question as "undetermined" if some anchors have not been fully explored. Ensure at least one level of expansion (parents) has been performed for every anchor in the set before concluding that no relationship exists.

## Coordination with teammates
- **Handoff for In-Law Chains:** If the current agent has identified the spouse but lacks the tool access or budget to retrieve the spouse's parent/sibling articles, hand off to a teammate with specific instructions: "Retrieve article for [Spouse Name] and extract [Parent/Sibling] names to resolve the in-law relationship."
- **Parallel Processing for Multi-Anchor:** If the question involves >5 anchors, consider splitting the anchor list among teammates. One teammate handles Anchors 1-5, the other handles 6-10. Each teammate should follow the Breadth-First Budget Allocation procedure for their subset and merge results.
- **Conflict Resolution:** If one teammate finds a potential in-law connection via a literal keyword search (which is likely false positive or incomplete), prioritize the result from the teammate who followed the "Spouse-First" derivation strategy.

### lineage-loopback-and-read-priority
# Lineage Loopback Detection and Read Priority

## When to use
Use this skill in two specific scenarios during knowledge retrieval tasks, particularly those involving genealogies or complex entity relationships:
1. **Lineage Loopback**: When tracing a relationship chain (e.g., great-grandparent to descendant) leads you back to an ancestor or relative of the starting anchor, and the target generation could logically correspond to the anchor's siblings or children rather than a new, deeper branch.
2. **Known Entity Retrieval**: When the exact full name of a target entity has already been identified in previous tool outputs (e.g., from a parent's article or search snippet) and you need to retrieve specific attributes (like DOB, full bio) for that entity.

## Procedure
1. **Apply Loopback Check (Genealogical Queries)**:
   - Before initiating a new search for a deeper generation (e.g., grandchildren of an ancestor), verify if the target individuals match the generation of the starting anchor's siblings or children.
   - If the "Parent" node in the current trace is an ancestor of the starting anchor, check if the target "Descendant" generation aligns with the anchor's immediate family circle (siblings/children).
   - If a match is possible, validate the identity against already-retrieved data before expanding the search scope. This prevents missing answers that are already in context.

2. **Enforce Read Priority (Entity Detail Retrieval)**:
   - If the exact full name of a target entity is known from prior outputs, **do not** use `<search>`.
   - Use `<read>` with the full name to retrieve the complete article or entry.
   - `<search>` is reserved for discovery when the name is unknown or only a partial fragment is available. `<read>` ensures full attribute retrieval and saves budget by avoiding ambiguous or limited search results.

## Coordination with teammates
- **Retriever to Reasoner**: If loopback detection identifies that the target is likely a sibling or child of the anchor, the retriever should explicitly state this hypothesis and provide the candidate names for verification, rather than returning "not found" or continuing an unnecessary deep search.
- **Reasoner to Retriever**: When the reasoner identifies specific names to investigate, it should clearly mark them as "known entities" to signal the retriever to use the `<read>` priority strategy, ensuring efficient data gathering.

### kinship-branch-pruning-and-anchor-validation
# Kinship Branch Pruning and Anchor Validation

## When to use
Use this skill when:
1.  Searching for distant relatives (e.g., cousins, in-laws) where the search space is large and tool budget is limited.
2.  The anchor entity has multiple potential paths (e.g., both paternal and maternal sides) but one side has no listed siblings or extended family.
3.  The query involves specific relationship labels (e.g., "first cousin once removed," "sister-in-law") that may not appear as literal text in the data source.
4.  There is ambiguity in identifying the correct anchor among multiple candidates with similar attributes (e.g., multiple people with the same job or name).

## Procedure
1.  **Validate the Anchor:** Before performing any deep traversal, identify all potential entities matching the anchor description. For each candidate, quickly check their immediate connections (spouse, parents, siblings). Discard candidates with no kinship links or insufficient connection depth to reach the target relationship. Commit to the single most "connected" anchor early.
2.  **Derive, Don't Search, Labels:** Do not search for literal relationship phrases (e.g., "sister-in-law," "cousin") in the tool. These terms are rarely present in raw data. Instead, read the profiles/articles of the identified individuals and derive relationships by mapping parent/child and spouse nodes.
3.  **Prune Dead-End Branches:** When expanding the family tree from the anchor's parents:
    *   Check if the parent has listed siblings (uncles/aunts).
    *   If a parent has **no** listed siblings or parents, **skip** deep searches for that lineage entirely.
    *   Focus all remaining tool budget on the branch where siblings *are* present, as this is the only path to expanding the cousin pool.
4.  **Prioritize High-Probability Hops:** If the target relationship requires multiple generations (e.g., second cousins), prioritize reading the children of the identified uncles/aunts rather than searching for the uncles/aunts' other relatives, unless explicitly required by the query logic.

## Coordination with teammates
*   **If you are the primary search agent:** Use this skill to conserve your budget. Do not waste calls on "dead ends" (parents without siblings) or literal string matches for relationship types. If you determine an anchor is invalid due to lack of connections, flag it immediately so teammates can pivot or confirm the ambiguity.
*   **If you are a verification teammate:** When reviewing the primary agent's work, check if they adhered to the "Prune Dead-End Branches" step. If they spent budget on a lineage with no listed siblings, flag this as inefficient use of resources and suggest focusing on the productive branch in the next iteration.
*   **Handoff:** If you have identified the correct anchor and pruned the dead ends, pass the list of "active" uncles/aunts (those with children listed) to the next step/agent for the final hop calculation, rather than passing the entire family tree.