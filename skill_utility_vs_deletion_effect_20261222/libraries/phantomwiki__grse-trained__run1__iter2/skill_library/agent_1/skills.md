### systematic-kinship-tree-traversal
# Systematic Kinship Tree Traversal

## When to use
Use this skill when the query involves tracing family relationships (e.g., grandparent, cousin once removed, great-uncle) or retrieving specific attributes (e.g., date of birth, hobby) for individuals identified through a multi-step relationship chain. It applies when previous attempts failed due to stopping at a dead-end lineage, misinterpreting generation counts, or assuming data is missing without exhausting all branches.

## Procedure
1.  **Map the Relation Graphically**: Break down the relationship into explicit steps. Define intermediate nodes (e.g., "Sister-in-law" -> "First Cousin" -> "First Cousin Once Removed").
2.  **Expand All Lineages (Paternal & Maternal)**: If a relation requires a grandparent or parent, and the first lineage (e.g., father's side) yields no results, do not stop. Systematically search the other lineage (e.g., mother's side) by retrieving the spouse's parents.
3.  **Verify Generation Jumps**: Explicitly count generations. For "grandchild," you must find the children of the intermediate person, then the children of *those* children. Do not equate "grandchild" with "child." For "cousin once removed," look for the children of first cousins or the first cousins of parents.
4.  **Exhaust All Candidate Branches**: If an intermediate role has multiple candidates (e.g., multiple sisters-in-law or friends), explore all of them. Do not conclude data is missing until all potential branches connecting to the target relation are checked.
5.  **Retrieve Full Articles for Final Targets**: Once the specific individual(s) are identified, explicitly retrieve their full data/article. Do not stop at name identification. Read the full content to extract the specific requested attribute (e.g., DOB, hobby) to avoid hallucinations or missing data.

## Coordination with teammates
If the task involves complex data retrieval where one agent may run out of tool calls or context, coordinate by:
1.  **Task Decomposition**: If one agent identifies the lineage structure, the other should handle the attribute extraction for the final entities to ensure no steps are missed due to resource constraints.
2.  **Cross-Verification**: Share the "Map of Relation" (Step 1) with teammates to ensure everyone is looking at the correct generation and lineage before concluding an answer.
3.  **Hand-off on Dead-ends**: If an agent hits a dead-end in one lineage, explicitly state "Paternal line exhausted, switching to Maternal" to prevent teammates from redundantly searching the same failed path.

### forward-kinship-priority-and-batch-sweep
# Forward Kinship Priority and Batch Sweep

## When to use
Use this skill when navigating kinship trees with limited tool calls, particularly when:
1.  The relation chain involves multiple generations (e.g., parent -> child -> grandchild).
2.  The agent is at risk of exhausting its tool limit before reaching the terminal entities (the final answer nodes).
3.  The query involves counting descendants or identifying specific individuals at the end of a chain where multiple candidates (e.g., "friends of X," "children of Y") must be checked.

## Procedure
1.  **Forward Path Priority**: Immediately retrieve the articles for the direct intermediate nodes in the relation chain (e.g., if looking for a great-granddaughter, first read the grandparent's children). Do **not** spend tool calls on deep ancestral branches (e.g., great-great-grandparents) or broad family name searches until the forward descent path is fully resolved.
2.  **Buffer Management**: Reserve at least 2 tool calls for the final target entities or verification steps. If the chain is not yet resolved and only 2 calls remain, stop exploring side branches or ancestors and focus entirely on the direct line of descent.
3.  **Terminal Node Batch Sweep**: Once the chain resolves to a set of potential final entities (e.g., "friends of Person A" or "children of Person B"), do not search for their descendants individually using specific keywords (e.g., "child of [Name]"). Instead, use the `read` tool to fetch the full articles of all these candidates simultaneously (up to the tool's batch limit).
4.  **Extract from Full Text**: Parse the retrieved full articles for the candidates to identify their children/grandchildren. Do not rely on search snippets or assume a count of zero if a direct keyword search for "grandchild" fails; the relationship is only visible in the full article text of the intermediate generation.

## Coordination with teammates
This skill is primarily for the agent performing the kinship traversal. If the agent identifies that it has exhausted its tool calls due to this priority failure, it should flag the issue for future runs by noting that "ancestral exploration delayed forward resolution." In team settings, if one agent identifies the intermediate nodes but runs out of budget, another agent can be tasked specifically with the "Batch Sweep" of the identified terminal candidates to ensure all descendant links are checked.