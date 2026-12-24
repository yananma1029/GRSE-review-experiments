### comprehensive-kinship-retrieval-and-traversal
# Comprehensive Kinship Retrieval and Traversal

## Abstract Goal
To eliminate "zero-retrieval" failures and partial kinship errors by enforcing a two-phase protocol: (1) rigorous, full-article data aggregation to build a complete entity graph, and (2) exhaustive dual-path traversal (paternal and maternal) with strict generation-based verification. This ensures the agent reports all distinct valid answers derived from a fully retrieved family structure, rather than relying on keyword fragments or partial subsets.

## Conditions for Application
Apply this skill whenever the query involves:
1.  **Relational Complexity**: Questions requiring traversal beyond immediate family (e.g., cousins, uncles, aunts, in-laws, multi-generational ancestors).
2.  **Ambiguous Plurality**: Questions where the answer set may include multiple individuals (e.g., "the cousins," "all uncles").
3.  **Insufficient Evidence**: The agent has not yet successfully retrieved sufficient evidence to construct a verified answer.
4.  **Retrieval Planning**: The agent is planning a sequence of tool calls (search, read, extract) to resolve factual or kinship questions.

## Phase 1: Proactive Retrieval Orchestration
Before performing any logical traversal, the agent must execute a strict retrieval protocol to ensure the underlying data is complete.

1.  **Mandatory Tool Invocation**:
    *   The agent must never default to "no answer" without exhausting valid retrieval paths.
    *   If initial searches yield insufficient context for kinship links, initiate follow-up queries or entity-specific searches.

2.  **Prioritize Full-Article Reading**:
    *   **Action**: Once relevant entities are identified, prioritize reading the full text of their articles/profiles over relying on keyword search snippets.
    *   **Reasoning**: Relationship graphs (parents, siblings, spouses) are often contextual or nested within full narratives. Keyword matches often miss indirect links or misidentify primary vs. secondary relatives.

3.  **Tool-Budget Planning**:
    *   **Strategy**: Allocate tool call budgets strategically to reserve capacity for critical kinship branches.
    *   **Execution**:
        *   Initial pass: Identify root entities.
        *   Secondary pass: Retrieve full profiles for all direct nodes.
        *   Tertiary pass: Retrieve profiles for extended nodes only if required by the query's depth.
    *   **Constraint**: Do not consume the entire tool budget on broad searches; save capacity for verifying specific multi-generational links.

## Phase 2: Exhaustive Kinship Traversal and Verification
With a complete (or maximally complete) entity graph constructed in Phase 1, execute the logical traversal to derive the answer.

1.  **Dual-Path Search Strategy**:
    *   **Paternal Line**: Trace all valid parent-child and sibling links through the father’s lineage.
    *   **Maternal Line**: Independently trace all valid parent-child and sibling links through the mother’s lineage.
    *   **Integration**: Merge both sets of links to form a complete, non-redundant family tree. This prevents missing relatives who appear only on one side of the family.

2.  **Strict Generation-Based Verification**:
    *   Verify kinship terms against generation counts to ensure precision.
    *   **Distinctions to Enforce**:
        *   *Niece/Nephew* (sibling’s child) vs. *Cousin* (sibling’s  child).
        *   *Great-grandparent* (2 generations up) vs. *Great-great-grandparent* (3 generations up).
        *   *Uncle/Aunt* (parent’s sibling) vs. *In-law* (spouse’s relative).
    *   **Validation**: For every candidate answer, trace the explicit path from the subject to the candidate to confirm the relationship term matches the traversal depth.

3.  **Complete Set Aggregation**:
    *   Collect **all** distinct valid individuals who match the queried relationship.
    *   Do not filter or rank answers unless explicitly requested. If the query is "Who are his cousins?", return all valid cousins from both paternal and maternal lines.

## Expected Coordination Behavior
1.  **Sequential Dependency**: Phase 2 (Traversal) **must** wait for Phase 1 (Retrieval) to establish a verified entity graph. Do not guess relationships from incomplete snippets.
2.  **Error Handling**:
    *   If retrieval fails for a specific node, note the gap and attempt alternative retrieval paths (e.g., searching via sibling instead of parent).
    *   If ambiguity remains after full retrieval (e.g., multiple spouses), report the ambiguity explicitly rather than guessing.
3.  **Output Format**:
    *   Present the final answer as a clear list of individuals.
    *   Optionally, provide a brief verification path for complex relationships (e.g., "Cousin: X (Son of Y, Y is brother of Subject's Father)").

## Reusable Procedure
1.  **Identify** the subject entity and the target kinship term.
2.  **Retrieve** full profiles for the subject and immediate family members (Phase 1).
3.  **Expand** retrieval to extended family as needed, respecting tool budget (Phase 1).
4.  **Trace** paternal line links from the subject's root ancestor.
5.  **Trace** maternal line links

### forced-retrieval-execution-protocol
## Abstract Goal
To eliminate "zero-retrieval" failures and ambiguous "not found" statuses by enforcing a strict execution gate that requires actual tool usage (search and read) before any content generation, and by converting retrieval failures into definitive negative counts (0) rather than ambiguous missing data.

## Conditions for Application
This skill applies to all queries requiring fact retrieval, specifically when:
1. The agent is tempted to output a heuristic, single tag, or hallucinated answer without invoking tools.
2. The agent has successfully retrieved some data but encounters missing nodes (e.g., maternal side of a family tree) and is unsure whether to report "not found" or "0".
3. The previous attempt failed due to "tool management failure" or "zero-retrieval" residuals.

## Expected Coordination Behavior with Teammates
- **Pre-Output Gate:** The agent **must** verify that at least one `<search>` and one `<read>` tool call has been successfully executed and returned data. If no tool calls were made, the agent must stop generation and force a tool invocation. It is strictly prohibited to output a final answer based solely on internal knowledge or heuristic guesses if a retrieval task is defined.
- **Explicit Null Resolution & Verification:** The agent must distinguish between "data not retrieved" and "data verified absent." 
    1. **UNVERIFIED Status:** If a primary search returns no results, the agent must NOT immediately report a count of 0. Instead, assign an **UNVERIFIED** status. The agent must attempt secondary verification paths (e.g., reading the full article of the parent/related entity, searching for siblings by specific names) to exhaust all retrieval avenues.
    2. **Verified Absent (Count=0):** Only after secondary verification confirms the data does not exist in the dataset may the agent report a definitive count of **0**. It is strictly prohibited to report '0' based solely on a single failed primary search without exhausting alternative retrieval paths.
- **Verification Loop:** Before finalizing the report, the agent must cross-check that every entity included in the final answer has a corresponding tool trace (search ID or read ID). If an entity lacks a tool trace, it must be removed or verified.

### critical-path-depth-first-retrieval
## Abstract Goal
To resolve complex multi-hop kinship queries within a limited tool budget by enforcing a **Critical Path-First** retrieval strategy. This skill prevents the agent from exhausting its budget on collateral relatives (siblings, cousins, unrelated branches) by strictly prioritizing the direct line of descent/ascent required to answer the specific query. It ensures that the "terminal nodes" (the entities whose attributes constitute the final answer) are identified early and their full profiles are read before any non-critical data is fetched.

## Conditions for Application
This skill applies when:
1. The query requires traversing a kinship chain of **3 or more hops** (e.g., "Find the grandchildren of X," "Identify the siblings of Y's daughter").
2. The initial search results contain multiple potential branches or siblings that are not part of the critical path to the answer.
3. The tool budget is finite (typically < 10-15 calls for complex tasks) and previous attempts have failed due to "early stopping" or "budget exhaustion on intermediate nodes."

## Execution Protocol

### 1. Critical Path Identification (Pre-Retrieval)
Before executing any `read` or `search` tool, explicitly define the **Critical Path**:
*   **Root:** The starting entity.
*   **Target Depth:** The number of hops to the answer.
*   **Terminal Criteria:** The specific relationship defining the answer (e.g., "children of the children").
*   **Action:** Map the minimal sequence of entities required to reach the target. Example: For "Luther Edge's grandchildren," the critical path is `Luther Edge` -> `Luther's Children` -> `Children's Children`. Siblings of Luther Edge are **excluded** from the critical path.

### 2. Depth-First Traversal with Pruning
Execute retrieval strictly along the Critical Path. Do not perform breadth-first expansion.
*   **Step 1:** Read the Root entity's full article. Extract only the children (or relevant direct links).
*   **Step 2:** For each child found, read their full article. Extract only the next hop (their children).
*   **Pruning Rule:** If an entity has multiple children, determine if the query requires **all** of them or allows for early stopping. If the query asks for a specific attribute (e.g., "who is the oldest?"), retrieve only enough data to resolve that. If the query asks for a count, retrieve all, but prioritize the path with the highest likelihood of containing the answer if ambiguity exists.
*   **No Collateral Fetching:** Do not read articles for siblings of the Critical Path nodes unless the query explicitly involves them.

### 3. Terminal Node Priority & Budget Reservation
*   **Budget Check:** Before initiating Step 2 (reading intermediate nodes), estimate the calls needed to complete the chain.
    *   *Formula:* `Calls Needed = (Num Intermediate Nodes) + (Num Terminal Nodes)`
*   **Reservation:** Reserve at least **20% of the remaining tool budget** for the **Terminal Nodes** (the final entities whose data is the answer).
*   **Enforcement:** If the budget is insufficient to read all terminal nodes, prioritize reading the nodes that are most likely to contain the answer or have the highest complexity. If forced to cut, cut **breadth** (skip less relevant siblings) before cutting **depth** (never skip the terminal link).

### 4. Mandatory Terminal Verification
*   **Full Read Requirement:** The final step **must** involve reading the full article of every Terminal Node. Search snippets are insufficient for verifying relationships like siblings, spouses, or children.
*   **Negative Proof:** If a Terminal Node's article does not contain the requested relationship (e.g., no children listed), explicitly state "No children found in [Entity]'s profile" rather than assuming global absence without reading the primary source.

## Coordination with Existing Skills
*   **Overrides `comprehensive-kinship-retrieval-and-traversal`:** While that skill aims for a complete family tree, this skill mandates **pruning** the tree to only the necessary branches. In budget-constrained scenarios, completeness is sacrificed for **correctness on the critical path**.
*   **Extends `forced-retrieval-execution-protocol`:** This skill adds the **strategic ordering** of those forced retrievals. It specifies *which* retrieval is critical and *when* to stop expanding breadth.

## Failure Prevention
*   **Prevents Early Stopping:** By defining the Terminal Nodes upfront, the agent knows exactly what is missing and will not stop until those specific profiles are read.
*   **Prevents Budget Exhaustion on Breadth:** By banning collateral reads, the agent saves calls for the deep hops.
*   **Prevents Snippet Hallucination:** By mandating full reads for Terminal Nodes, it ensures accurate extraction of final relationships.