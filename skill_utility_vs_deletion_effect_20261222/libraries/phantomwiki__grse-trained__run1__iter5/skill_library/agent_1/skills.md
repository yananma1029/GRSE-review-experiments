### forward-kinship-priority-and-batch-sweep
# Forward Kinship Priority and Batch Sweep

## When to use
Use this skill when navigating kinship trees with limited tool calls, particularly when:
1.  The relation chain involves multiple generations (e.g., parent -> child -> grandchild).
2.  The agent is at risk of exhausting its tool limit before reaching the terminal entities (the final answer nodes).
3.  The query involves counting descendants or identifying specific individuals at the end of a chain where multiple candidates (e.g., "friends of X," "children of Y") must be checked.

## Procedure
1.  **Forward Path Priority**: Immediately retrieve the articles for the entities defined by the *immediate next relational hop* in the chain (e.g., if the current node is Person A and the next step is 'friends of Person A', retrieve the articles for those friends). Do **not** spend tool calls on deep ancestral branches, side branches, or broad family name searches of previously identified nodes until the immediate next hop is fully resolved.
2.  **Buffer Management**: Reserve at least 2 tool calls for the final target entities or verification steps. If the chain is not yet resolved and only 2 calls remain, stop exploring side branches or ancestors and focus entirely on the direct line of descent.
3.  **Terminal Node Batch Sweep**: Once the chain resolves to a set of potential final entities (e.g., "friends of Person A" or "children of Person B"), do not search for their descendants individually using specific keywords (e.g., "child of [Name]"). Instead, use the `read` tool to fetch the full articles of all these candidates simultaneously (up to the tool's batch limit).
4.  **Extract from Full Text**: Parse the retrieved full articles for the candidates to identify their children/grandchildren. Do not rely on search snippets or assume a count of zero if a direct keyword search for "grandchild" fails; the relationship is only visible in the full article text of the intermediate generation.
5.  **Hard Stop Verification**: Before finalizing the answer, verify that full articles have been successfully retrieved for *all* terminal candidates (e.g., all siblings or children of the identified intermediate entities). Ensure no candidate was skipped or failed to load; if any terminal candidate's article is missing, retrieve it before reporting the final count or identification.

## Coordination with teammates
This skill is primarily for the agent performing the kinship traversal. If the agent identifies that it has exhausted its tool calls due to this priority failure, it should flag the issue for future runs by noting that "ancestral exploration delayed forward resolution." In team settings, if one agent identifies the intermediate nodes but runs out of budget, another agent can be tasked specifically with the "Batch Sweep" of the identified terminal candidates to ensure all descendant links are checked.

### comprehensive-kinship-entity-resolution
# Comprehensive Kinship Entity Resolution

## When to use
Use this skill when navigating long chains of relational questions (e.g., "Who is the sister of X's father?", "Find the great-uncle's birth date") where the number of required hops exceeds the available tool call budget or when previous attempts failed due to redundant narrow queries, stopping at dead-end lineages, misinterpreting generation counts, or assuming data is missing without exhausting all branches. It is applicable whenever the query involves tracing lateral, vertical, or complex compound family relationships (e.g., cousins once removed, in-laws) or retrieving specific attributes for individuals identified through such chains.

## Procedure
1.  **Map the Relation Graphically**: Break down the complex relationship into explicit, discrete steps. Define all intermediate nodes (e.g., "Sister-in-law" -> "First Cousin" -> "First Cousin Once Removed") to create a clear traversal path from the known entity to the target entity.
2.  **Prioritize Target-Centric Lineages**: When tracing lateral relatives or complex branches, prioritize the lineage that most directly connects to the specific attribute or relation requested. This prevents wasting tool calls on irrelevant branches that are less likely to contain the solution.
3.  **Shift to Full-Entity Queries**: Instead of constructing narrow, relationship-specific queries (e.g., "parents of [Name]" or "siblings of [Name]"), construct broad queries using the full name of the current known entity (e.g., "[First Name] [Last Name] biography" or simply "[First Name] [Last Name]"). This ensures that comprehensive profile information is retrieved in a single step.
4.  **Batch Relational Link Resolution**: Extract all necessary relational links (parents, children, siblings, spouses) from the full entity profile retrieved in Step 3. Resolve multiple hops in one logical step rather than issuing separate tool calls for each relationship type, thereby preventing tool exhaustion in long kinship chains.
5.  **Verify Generation Jumps and Attributes**: Cross-reference the retrieved data against the graphical map from Step 1 to verify correct generation counts and lateral distances. If the target attribute (e.g., date of birth, hobby) is present in the retrieved profile, extract it directly; if not, use the newly resolved relatives as the "known entity" and repeat Steps 3-4.

## Coordination with teammates
If the entity is public and biographical data is insufficient to resolve the kinship chain, coordinate with a general research agent to find specific biographical notes or obituaries that list immediate family. If the query involves private individuals where no public profile exists, hand off to a database specialist to query structured family records or genealogical databases, as this skill relies on the existence of comprehensive entity articles for batch resolution.

### multi-candidate-kinship-triage
# Multi-Candidate Kinship Triage and Definition Verification

## When to use
Use this skill when a question identifies a subject by a generic attribute (e.g., hobby, occupation) that matches multiple entities, or when the specific kinship term (e.g., "great-uncle") is not explicitly present in the retrieved family tree data. It is essential for preventing tool budget exhaustion in multi-branch scenarios and ensuring logical completeness in relationship mapping.

## Procedure
1. **Identify All Candidates:** Retrieve all entities matching the subject's attribute. Do not filter candidates based on the grammatical number (singular/plural) of the question; assume a systematic check is required for all matches.
2. **Triage by Probability:** Rank candidates based on available metadata (e.g., family size, explicit links in other queries). Reserve a strict tool budget for the top 2–3 most probable candidates.
3. **Execute Batched Discovery:** For the top candidates, use batched `read` operations for intermediate nodes (parents, siblings) rather than individual `search` calls for each relative. This minimizes overhead and allows for parallel verification of branches.
4. **Pivot on Dead Ends:** If a candidate's lineage fails to resolve the target relationship within a few steps, immediately pivot to the next candidate. Do not exhaust the budget on unrelated sub-branches of a failed candidate.
5. **Apply Logical Kinship Definitions:** If a specific label (e.g., "great-uncle") is not found, programmatically verify the definition against the retrieved tree. For example, check for a "sibling of a grandparent" to satisfy a "great-uncle" query, or a "sibling of a parent" for an "uncle" query. Treat these logically derived entities as valid candidates.

## Coordination with teammates
When acting as the primary searcher, provide teammates with a consolidated map of all identified candidates and their status (resolved, dead-end, or pending). Explicitly note where logical definitions were applied to resolve terminological gaps. If the tool budget is nearing exhaustion, prioritize completing the current candidate's verification rather than starting new branches, and hand off the list of remaining unverified candidates for potential subsequent rollout or human review.