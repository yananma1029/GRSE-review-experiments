### exhaustive-kinship-bfs
# Exhaustive Kinship BFS

## When to use
Use this skill when answering questions that require tracing family relationships across multiple generations (e.g., "Find the grandchildren of X", "Identify the uncles of Y", "Count the great-aunts of Z"). This is critical when the family tree has multiple siblings or when the relationship path involves in-laws/spouses, as single-path or gender-biased searches often miss valid branches.

## Procedure
1.  **Map the Relation Chain**: Explicitly break down the question into a sequence of single-step kinship hops (e.g., Grandmother -> Daughter -> Son). Identify the "anchor" person and the target relation term.
2.  **Breadth-First Generation Scan**:
    *   At each step of the chain, retrieve information for **ALL** immediate relatives of the current anchor node that match the required relationship (e.g., if looking for children, retrieve articles for *all* sons AND daughters; if looking for siblings, retrieve *all* brothers and sisters).
    *   Do not prune branches based on assumptions (e.g., do not assume "grandson" cannot come from a daughter).
    *   Do not assume a relationship is undefined if one specific sibling has no children; check the children of *all* siblings.
3.  **Handle In-Law/Cross-Lineage Connections**:
    *   If the relation chain involves a spouse (e.g., "sister-in-law", "wife's brother"), explicitly retrieve the article for the spouse to identify their siblings/parents.
    *   If counting ancestors (e.g., grandparents), retrieve articles for **both** parents of the target individual, and if necessary, their parents, to ensure cross-lineage ancestors (via marriage) are not missed.
4.  **Verify Depth Before Descending**: Before moving to the next generation (e.g., from children to grandchildren), ensure you have fully enumerated the current generation. If tool budget is tight, prioritize retrieving the *existence* and *gender* of all immediate children before diving deep into any single child's descendants.
5.  **Final Validation**: Confirm the final identified individuals match the exact kinship term and generation depth requested in the question. Ensure no raw tool call syntax or unprocessed search results are included in the final report.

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
   - Within the spouse's article, locate their **parents** (for mother/father-in-law) or **siblings** (for brother/sister-in-law).
   - *Example:* To find `Person A`'s mother-in-law, retrieve `Person A`'s spouse `Person B`, then read `Person B`'s article to find `Person B`'s mother.

2. **Enforce Breadth-First Budget Allocation for Multi-Anchor Queries:**
   - If the question involves multiple anchors (e.g., a list of 10 people), do **not** spend more than 50% of your tool budget on deep dives into a single anchor's extended family (e.g., skipping grandparents).
   - **Pass 1 (Shallow BFS):** Retrieve the parent articles for **all** anchors first. This ensures you have a baseline of immediate lineage for every candidate.
   - **Pass 2 (Targeted Deep Dive):** Only after Pass 1 is complete, use remaining budget to retrieve grandparent articles for anchors where the parent article suggests a potential match (e.g., the parent has siblings listed who might be the target's aunts/uncles).

3. **Verify All Anchors Before Concluding:**
   - Do not mark a multi-anchor question as "undetermined" if some anchors have not been fully explored. Ensure at least one level of expansion (parents) has been performed for every anchor in the set before concluding that no relationship exists.

## Coordination with teammates
- **Handoff for In-Law Chains:** If the current agent has identified the spouse but lacks the tool access or budget to retrieve the spouse's parent/sibling articles, hand off to a teammate with specific instructions: "Retrieve article for [Spouse Name] and extract [Parent/Sibling] names to resolve the in-law relationship."
- **Parallel Processing for Multi-Anchor:** If the question involves >5 anchors, consider splitting the anchor list among teammates. One teammate handles Anchors 1-5, the other handles 6-10. Each teammate should follow the Breadth-First Budget Allocation procedure for their subset and merge results.
- **Conflict Resolution:** If one teammate finds a potential in-law connection via a literal keyword search (which is likely false positive or incomplete), prioritize the result from the teammate who followed the "Spouse-First" derivation strategy.