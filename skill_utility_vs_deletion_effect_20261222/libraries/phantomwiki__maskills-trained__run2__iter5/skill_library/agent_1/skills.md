### multi-hop-genealogical-search-verification
### Abstract Goal
To ensure the accurate and complete resolution of complex genealogical relationship chains by systematically traversing family trees, distinguishing precise relationship semantics, and rigorously verifying every link in the chain against source data.

### Conditions for Application
Apply this skill when:
1.  **Multi-hop Traversal is Required:** The query requires following a chain of relationships longer than one step (e.g., Grandfather, Second Cousin, First Cousin Once Removed).
2.  **Complex Relationship Terminology:** The prompt uses specific genealogical terms that can be ambiguous or easily misinterpreted (e.g., "daughter-in-law" vs. "wife", "son-in-law" vs. "son", "cousin" vs. "sibling").
3.  **Missing Data or "Not Found" Results:** An initial search returns "Not Found" for a critical link in the chain, indicating that a different search strategy or entity resolution approach is needed.
4.  **Verification of Identity:** The agent has identified a candidate for a relationship but needs to confirm specific details (dates, parentage) to rule out hallucinations or incorrect entity matches.

### Coordination Behavior
*   **Semantic Precision:** Before searching, explicitly define the relationship path in logical steps. For example, convert "daughter-in-law of X" to "Wife of X's Son" and "grandfather of X" to "Father of X's Father".
*   **Exhaustive Search Strategy:**
    *   If a direct article for a person lacks parent/sibling info, immediately search for the *parent's* or *sibling's* articles.
    *   Use reverse-search patterns: Instead of just looking for "Child of A", search for "A's children" or check the articles of all known siblings of A's partner.
    *   Do not accept "Not Found" as a final answer until all potential intermediate nodes (siblings, alternate spellings, direct parent/child articles) have been queried.
*   **Fact Verification:**
    *   Cross-reference every link in the chain. If identifying a "first cousin once removed," explicitly verify the parent of the cousin AND the parent of the once-removed individual.
    *   Check specific fields (DOB, DOY, parent names) in the retrieved articles. If a specific fact (like a date) is missing, check related articles (e.g., the person's spouse or parent) before concluding the data does not exist.
*   **Teammate Communication:**
    *   When a link is verified, report the specific source article used.
    *   When a relationship term is ambiguous, state the interpreted path clearly (e.g., "Interpreting 'daughter-in-law' as the wife of Earle Coe's son, [Name]").
    *   If multiple candidates exist for a relationship step, list them and explain the criteria used to select the correct one based on the source data.

### resource-constrained-iterative-entity-resolution
# Resource-Constrained Iterative Entity Resolution

## Abstract Goal
To prevent premature termination of search processes when named entities or critical relationship links are not immediately found, by employing iterative decomposition of search terms, resolving subject ambiguities through cross-referencing specific attributes (e.g., DOB), and prioritizing high-yield nodes to maximize coverage within a finite tool-call budget.

## Application Conditions
This skill applies when:
0. **Recovery Scope (Non-Override):** This skill is strictly a *recovery strategy* for failed, ambiguous, or stagnant lookups. It must NOT override or interfere with standard, successful direct retrieval flows. If a query resolves cleanly via direct search, this skill is not triggered.
1.  **Missing Link Stagnation:** The agent identifies a critical missing node (e.g., parents of in-laws, siblings of grandparents) but fails to retrieve it using the full name, or reports "Not Found" without attempting alternative search strategies.
2.  **Ambiguous Subject Identification:** Multiple candidates exist for a subject (e.g., "Andrew" vs. "Taylor") and the correct path depends on resolving this ambiguity using specific metadata (such as Date of Birth or Occupation) before traversing the tree.
3.  **Budget Pressure:** The agent has a limited number of tool calls and must decide whether to continue broad enumeration or switch to a targeted, single-path deep traversal of the most probable candidate to ensure at least one complete lineage is verified.
4.  **Relationship-to-Query Mapping Gap:** The agent struggles to translate complex relational terms (e.g., "great-aunt") into actionable field-level searches (e.g., "siblings of grandparents") and defaults to guessing or giving up.

## Execution Strategy

### 1. Iterative Entity Decomposition
When a direct search for `[Full Name]` fails or yields insufficient data:
-   **Decompose:** Search for the surname or key family cluster (e.g., "Volz").
-   **Scan & Filter:** Retrieve all articles containing the surname and scan for the first name, initials, or associated keywords (e.g., "Odessa" within "Volz" articles).
-   **Contextual Search:** If the entity is a parent/in-law, search for the children's names + "father" or "mother" to find the parent's article via back-links.

### 1.5 Mandatory Fallback Protocol
If a direct name search returns 'Not Found' or 'Insufficient Data', the agent MUST execute at least one iterative decomposition step (such as searching by surname or family cluster) before reporting exhaustion, termination, or defaulting to 'Unknown'. Silence or immediate failure after a single failed direct lookup is prohibited.
### 2. Ambiguity Resolution via Metadata
Before committing to a search path for a subject with multiple candidates:
-   **Attribute Matching:** If the query provides a specific attribute (e.g., "DOB: 1919-10-06"), retrieve the profiles of all potential candidates.
-   **Verification:** Compare the attribute against the retrieved data. Only proceed with the traversal for the candidate whose metadata matches the query constraint.
-   **Fallback:** If exact data is missing, prioritize the candidate with the most extensive existing documentation in the knowledge base, as this is statistically more likely to contain the required deep-tree information.

### 3. Resource-Constrained Traversal Prioritization
To maximize success within a tool-call limit:
-   **Conditional Single-Path Prioritization:** For non-ambiguous deep-tree nodes, avoid breadth-first enumeration. Select the *single* most probable candidate and perform a deep-dive traversal.
-   **Dual-Path Verification Override:** When resolving ambiguous relationship terms (e.g., 'grandmother', 'first cousin once removed') or identifying parents where maternal/paternal lines or primary/secondary candidates are plausible, the agent MUST verify both plausible paths before declaring a node unresolvable. This requirement overrides the 'Single-Path Prioritization' heuristic to prevent premature termination of valid alternative branches.
-   **High-Yield Node Selection:** Prioritize fetching articles that list multiple relatives at once (e.g., a parent's article listing all children) over individual leaf nodes, as this resolves multiple missing links per tool call.
-   **Negative Constraint Check:** Before finalizing a relative, verify that the relationship path does not accidentally traverse through a spouse (in-law) rather than a blood relative, unless the query explicitly includes in-laws.

## Coordination Behavior
-   **With Existing Skills:** This skill complements `multi-hop-genealogical-search-verification`. The verification skill ensures *accuracy* of the final answer; this skill ensures *completeness* of the data retrieval before verification can occur.
-   **Team Role:** If operating in a multi-agent setup, the agent applying this skill should act as the "Retriever." It must persist in resolving the raw entity data. If it exhausts its local budget without success, it should explicitly flag the *specific* unresolved node and the *specific* ambiguity encountered (e.g., "Could not distinguish Andrew vs. Taylor; retrieved both, need DOB check") to hand off to a verification agent or a human, rather than silently defaulting to "Unknown."

### gender-constrained-relationship-resolution
## Abstract Goal
To eliminate the specific failure mode where the agent selects a candidate entity (e.g., "Lesley") that fits the structural depth of a relationship chain but violates the explicit gender constraint of the target term (e.g., "grandson"), thereby ensuring factual correctness in the final answer.

## Conditions for Application
This skill applies whenever the query involves a **gender-specific kinship term** (such as son, daughter, grandson, granddaughter, uncle, aunt, brother, sister, nephew, niece) and the agent has identified one or more candidate entities that satisfy the generational/structural hierarchy but whose gender has not been explicitly confirmed via source data.

It is triggered particularly when:
1. The agent is mapping a term like "grandson" to a node in the family tree.
2. There is ambiguity in the candidate pool (e.g., both male and female siblings exist).
3. The initial retrieval returns a female candidate for a male-specific term (or vice versa) without an explicit check of the candidate's gender field or biographical data.

## Expected Coordination Behavior with Teammates
1. **Pre-Selection Verification Checkpoint**: Before finalizing any entity as the answer to a gendered term, the agent must pause and explicitly verify the candidate's gender against the source article or database entry. If the gender is not explicitly stated, the agent must perform an additional search for the candidate's name + "gender" or "biography" to confirm.
2. **Sibling/Parent Cross-Reference**: If the gender of the direct candidate is uncertain, the agent must search for the candidate's siblings. If siblings of the opposite gender are found and described in a way that matches the "missing" child of the chain, the agent must re-evaluate the primary candidate.
3. **Rejection Protocol**: If a candidate's gender contradicts the query term (e.g., selecting "Lesley" for "grandson"), the agent must immediately discard that candidate and re-execute the search for the parent's children, specifically filtering for the required gender. This overrides any "best guess" or "closest match" heuristics based solely on name similarity or birth year.
4. **Reporting Ambiguity**: If multiple candidates of the correct gender exist, or if the source data is silent on gender for the primary candidate, the agent should flag this as a high-risk ambiguity and prioritize verifying the birth record or explicit mention in the source text before proceeding.