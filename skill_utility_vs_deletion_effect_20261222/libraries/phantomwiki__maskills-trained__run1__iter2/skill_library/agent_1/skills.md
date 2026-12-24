# Exhaustive Kinship Traversal and Verification

## Abstract Goal
To eliminate errors in family relationship retrieval by enforcing a dual-path search strategy (paternal and maternal) and strict generation-based verification of kinship terms (e.g., distinguishing niece from cousin, great-grandparent from great-great-grandparent). This skill ensures that the agent reports all distinct valid answers derived from the complete family structure, rather than a partial or filtered subset.

## Conditions for Application
Apply this skill whenever the query involves:
1.  **Complex Kinship**: Questions requiring traversal beyond immediate family (e.g., cousins, uncles, aunts, in-laws).
2.  **Ambiguous Plurality**: Questions where the answer set may include multiple individuals (e.g., "the cousins," "the children") and the agent must not filter out valid paths based on linguistic singulars unless explicitly constrained.
3.  **Generation Counting**: Queries requiring precise upward or downward movement across generations (e.g., identifying a great-grandparent).

## Procedure
1.  **Dual-Line Initialization**: Identify the target individual. Explicitly retrieve and record **both** the paternal parent and the maternal parent. Do not stop at the first identified parent.
2.  **Exhaustive Branching**: For each parent identified in Step 1, retrieve **all** their siblings (aunts/uncles). Then, for **each** sibling, retrieve **all** their children (cousins/nephews/nieces). Repeat this expansion for both the paternal and maternal branches independently.
3.  **Strict Relationship Verification**:
    *   **Niece/Nephew vs. Cousin**: A niece/nephew is the child of a sibling. A cousin is the child of a sibling’s sibling (or the sibling’s child if referring to your own lineage). Explicitly verify the parent of the candidate individual to ensure they are the child of the correct intermediate node.
    *   **Generation Counting**: Count steps upward carefully.
        *   Parent = 1 step.
        *   Grandparent = 2 steps.
        *   Great-Grandparent = 3 steps.
        *   Great-Great-Grandparent = 4 steps.
    *   Do not assume a relationship based on name similarity or proximity in text; verify via explicit parent/child fields in the data.
4.  **Comprehensive Answer Aggregation**: Collect **all** individuals who satisfy the relational criteria across all branches. Do not filter out candidates because the question uses a singular pronoun (e.g., "the daughter") if multiple distinct paths lead to valid daughters. Report the full list of distinct values.

## Coordination Behavior
*   **To Reasoner/Agent 2**: Provide a structured report listing all valid candidates with their specific relationship path (e.g., "Target -> Father's Brother -> Brother's Daughter"). If multiple paths lead to the same individual, list them but deduplicate in the final count.
*   **To Self**: If a tool call limit is approached, prioritize verifying the *existence* of siblings and their children over retrieving non-essential attributes (like DOB) until the kinship structure is confirmed. If attributes are critical, batch requests efficiently to retrieve multiple entities' details in as few calls as possible.