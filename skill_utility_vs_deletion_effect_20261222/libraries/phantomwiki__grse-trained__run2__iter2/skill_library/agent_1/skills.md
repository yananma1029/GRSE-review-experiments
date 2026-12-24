### rigorous-family-relation-mapping
# Rigorous Family Relation Mapping

## When to use
Use this skill whenever the task involves navigating genealogical or family relationship chains, specifically when:
1. Identifying individuals based on relation labels (e.g., "brother-in-law", "sibling", "uncle").
2. Traversing multi-step family connections (e.g., finding a cousin, great-grandchild).
3. Retrieving attributes (e.g., occupation, birth date) for a specific person identified through a family path.

## Procedure
1.  **Strict Semantic Definition**: Before identifying a person, rigorously define the relation term using standard genealogical logic.
    *   *Sibling*: Includes **all** brothers and sisters. Do not default to one gender or the first name found.
    *   *Brother-in-law*: Primarily the brother of a spouse or the husband of a sibling. **Do not** conflate with "uncle" (brother of a parent) or "husband of an aunt".
    *   *Uncle*: Brother of a parent.
    *   *Cousin*: Child of an aunt/uncle (sibling of a parent), **not** the child of a sibling-in-law (which would be a niece/nephew or cousin depending on specific lineage, but strictly check biological links first).
2.  **Budget-Aware Enumeration & Pruning**:
    *   *Valid Candidate Resolution*: If multiple individuals satisfy a relation (e.g., multiple siblings), the chain must be resolved for **all** such individuals unless a unique constraint (e.g., specific name or role) is provided. Do not arbitrarily select one if the final attribute depends on the specific person.
    *   *Path Pruning*: Identify the unique valid path based on gender/role constraints before retrieving intermediate nodes. Do not exhaust tool budget on ambiguous branches if a unique valid path is apparent. **Always reserve at least 1 tool call for the final target's attribute retrieval.**
    *   *Efficiency*: Focus on tracing valid branches efficiently rather than 'reading everything.' Verify against search results to ensure no *relevant* candidates are omitted, but avoid dead ends.
3.  **Explicit Attribute Verification**: When reading an article to establish a link (e.g., checking a parent's article to find a sibling), explicitly extract and record **all** relevant fields, including "siblings," "spouse," and "children." Do not assume a field is empty if it was not immediately visible; re-check the source.
4.  **Target Attribute Retrieval**: Once the final target person is identified via the relation chain, explicitly retrieve and read their specific article to extract the requested attribute (e.g., occupation). Do not mark data as "unknown" if the person's article was previously accessed or is accessible within budget.

## Coordination with teammates
*   **To Reasoner/Planner**: When providing a list of relatives, clearly distinguish between biological and in-law relations. If multiple siblings exist, provide the full list to allow the planner to select the correct path.
*   **To Retriever (Self-Check)**: Before concluding a search, verify that the last identified person's full profile has been read for the specific question attribute. If a previous step mentioned "siblings not found," double-check the source document before asserting the relation does not exist.
*   **Handoff**: When handing off a relation chain to another agent, include the full names of all intermediate nodes and explicitly state the logical connection (e.g., "A is the brother of B's spouse C") to prevent semantic drift.

### exhaustive-relation-derivation
# Exhaustive Relation Derivation and Aggregation

## When to use
*   When querying for family relationships (e.g., "cousins," "uncles," "grandchildren") that may not be explicitly stated as such in the data source.
*   When a relationship definition involves multiple potential intermediate nodes or paths (e.g., "all children of the parents' siblings").
*   When previous attempts failed because the agent assumed a relationship did not exist simply because the keyword (e.g., "cousin") was not found in the text, or because the agent only followed one valid path while ignoring others.

## Procedure
1.  **Deconstruct the Relationship Definition**: Break down the target relationship into its fundamental structural components (e.g., "cousin" = "child of sibling of parent"). Do not rely on the presence of the label in the data.
2.  **Identify All Anchors**: Identify all individuals who fit the starting point of the derivation chain (e.g., identify *all* parents of the target person, not just one).
3.  **Enumerate All Paths**: For each anchor, traverse the graph to find the next level of relatives (e.g., find *all* siblings of each parent).
4.  **Derive Implicit Relations**: For each intermediate node, retrieve the final target (e.g., find *all* children of each sibling). Treat the absence of the keyword "cousin" in the text as irrelevant; the derivation proves the relation exists.
5.  **Aggregate Uniquely**: Collect the results from all valid paths into a single set. Ensure that if multiple paths lead to the same individual, they are not duplicated. If the question asks for attributes of the found individuals (e.g., "friends of the cousins"), retrieve those attributes for *every* individual in the aggregated set.
6.  **Verify Completeness**: Cross-check that no valid branch was pruned early. If a node has multiple children or parents, ensure all were processed.

## Coordination with teammates
*   **Handoff Context**: When passing findings to another agent, explicitly state that the relationship was derived structurally, not just found via keyword search. Provide the full list of derived individuals.
*   **Conflict Resolution**: If another agent reports "no results" for a relationship, request their derivation steps. If they only used keyword search, override their conclusion with the structurally derived list from this skill.
*   **Data Integrity**: If aggregating attributes (like friends or addresses), ensure the other agent knows that the list of individuals is exhaustive. Missing one individual's data invalidates the entire answer, so emphasize the "union" nature of the result set.