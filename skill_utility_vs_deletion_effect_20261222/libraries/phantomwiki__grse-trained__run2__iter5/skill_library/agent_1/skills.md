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
4a. **Mandatory Physical Verification**: All potential intermediate nodes (siblings, cousins, etc.) must be physically retrieved and their full articles read. Do not assume a node has no children, spouses, or parents if their article has not been explicitly examined. A node cannot be pruned as 'empty' without direct verification of its content.
4b. **Batch Retrieval**: Batch-retrieve the full articles of all candidate anchors and intermediates before pruning any branch. This prevents premature negative conclusions due to partial data access and ensures sufficient context budget is allocated to verify every valid path.
5.  **Aggregate Uniquely**: Collect the results from all valid paths into a single set. Ensure that if multiple paths lead to the same individual, they are not duplicated. If the question asks for attributes of the found individuals (e.g., "friends of the cousins"), retrieve those attributes for *every* individual in the aggregated set.
5a. **Generational Depth Check**: Before concluding a search for higher ancestors (e.g., grandparents) is complete or continuing a search deeper than the data supports, verify the generational depth. If an identified parent of an intermediate node is the highest available ancestor in the retrieved data, stop. Do not search for a missing parent of an identified parent unless the generational gap explicitly requires it and the identified parent is confirmed to have no further ancestors in the source. Recognize that the identified parent *is* the grandparent if they are the parent of the intermediate node (parent of the target), rather than assuming a missing great-grandparent.
6.  **Verify Completeness**: Cross-check that no valid branch was pruned early. If a node has multiple children or parents, ensure all were processed.

## Coordination with teammates
*   **Handoff Context**: When passing findings to another agent, explicitly state that the relationship was derived structurally, not just found via keyword search. Provide the full list of derived individuals.
*   **Conflict Resolution**: If another agent reports "no results" for a relationship, request their derivation steps. If they only used keyword search, override their conclusion with the structurally derived list from this skill.
*   **Data Integrity**: If aggregating attributes (like friends or addresses), ensure the other agent knows that the list of individuals is exhaustive. Missing one individual's data invalidates the entire answer, so emphasize the "union" nature of the result set.

### tool-enforcement-and-budgeted-retrieval
# Tool Enforcement and Budgeted Retrieval

## When to use
Use this skill when the task requires retrieving specific facts from a knowledge base or genealogy graph where:
1. The agent is at risk of hallucinating answers or mimicking input data tags without verifying facts via tools.
2. The retrieval path to the target information involves multiple hops (e.g., >3 steps) and the agent has a limited tool-call budget (e.g., <10 calls).
3. Previous attempts failed due to either zero tool calls (hallucination) or exhausting the budget before reaching the target node.

## Procedure
1. **Mandatory Tool Engagement**: Before generating any factual answer, verify that the specific data point has not been retrieved via a `search` or `read` tool call. Never output answers that mimic input format tags (e.g., `<attribute>value</attribute>`) without explicit tool confirmation. If data is missing, initiate a tool call immediately.
2. **Path Estimation**: At the start of the retrieval process, estimate the number of hops (edges) remaining to reach the target individual or fact.
3. **Branch-Widening Strategy**: If the estimated remaining hops exceed 3, prioritize breadth over depth in intermediate steps. Use a single `read` or `search` call to retrieve all potential intermediate nodes in the widest branch (e.g., read all children of a common ancestor or all sisters in a generation) to expose their descendants simultaneously.
4. **Budget Reservation**: Reserve the final 1-2 tool calls specifically for verifying the target individual's details or confirming the final relation. Do not spend budget on redundant checks of already-verified ancestors.
5. **Batch Processing**: When multiple intermediate nodes are known, batch-read them in a single call if the tool supports it, to minimize call count and maximize information yield per call.

## Coordination with teammates
- **Retriever to Solver**: The retriever must return not just the final answer, but the chain of retrieved nodes. If the budget is exhausted before the target is found, explicitly flag the missing intermediate nodes so the solver does not assume they are empty.
- **Solver to Retriever**: If the solver identifies a potential alternative path, it should suggest adjusting the branch-widening focus to the new path rather than restarting the retrieval from scratch, preserving remaining budget.
- **General**: All agents must adhere to the "No Tool, No Answer" policy. If a teammate provides a fact without a tool trace, request verification before incorporating it into the final report.