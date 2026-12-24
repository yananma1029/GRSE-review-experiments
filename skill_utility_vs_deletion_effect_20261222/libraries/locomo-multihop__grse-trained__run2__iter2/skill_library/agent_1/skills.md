### multi-cue-evidence-sweep
## Retrieval Strategy for Activities and Creations

When the question asks for a list of actions (e.g., "What activities...") or items (e.g., "What [items] has [Speaker] [verb]..."), a single entity-based grep is insufficient. You must perform a second, targeted grep using action verbs or item nouns derived from the first batch's context or image captions.

### Rule 1: Activity Enumeration (e.g., "What activities...")
If the first grep for an entity (e.g., `turtle`) yields general mentions but fails to capture all distinct activities in the ground truth (e.g., missing `baths`):
1.  Extract specific food items or object names from image captions in the first batch (e.g., `strawberries`).
2.  Execute a second grep for common care/action verbs associated with the entity: `bath`, `feed`, `walk`, `hold`.
3.  Combine results to ensure all distinct verbs are captured (e.g., `feeds them strawberries` AND `gives them baths`).

**Example from failure:**
-   **Query:** "What activities does the speaker do with the turtle?"
-   **Failure:** Grep `turtle` missed D28:31 (`baths`) because the verb wasn't in the entity line.
-   **Fix:** Grep `bath|feed|strawberry` after initial `turtle` search.

### Rule 2: Creation/Recipe Enumeration (e.g., "What [items] has [Speaker] made...")
For questions asking what a speaker has created, you MUST filter for claims of completion.
1.  **Include:** Turns where the speaker explicitly states they made, cooked, or baked the item (e.g., "I made...", "I baked..."). Prioritize turns naming specific ingredients or result nouns (e.g., D20:10, D21:17).
2.  **Exclude:** Turns where the speaker only discusses, asks for, or expresses temptation to try the item (e.g., D3:11 "I want to try...").
3.  **Consistency:** Ensure the number of retrieved excerpts matches the number of distinct items in the ground truth. If a rollout retrieves only 3 excerpts but gold has 6, the filter was too aggressive or the second grep for item nouns (e.g., `recipe`, `baked`, `made`) was missing.

### Do NOT emit
-   `Answer:` prefix lines (you are the retriever).
-   Single-grep outputs for multi-part activity questions.
-   Excerpts describing only intent or desire (e.g., "I want to bake...") without actual creation claims.
-   Generic summaries that omit specific verbs like `bath` or `feed`.

### evidence-coverage-validation
## Rule 1: Distinct Category Prioritization
When answering "What activities does X do/participate in?", you must identify every **distinct category** mentioned in the evidence, not just the most frequent one.

*   **Failure Pattern:** Evidence contains `D15:11: 'organizing workshops'` and `D12:04: 'yoga retreat'`.
*   **Incorrect Output:** Only mentions "yoga retreat" (dominant category).
*   **Correct Action:** Output must include both "organizing workshops" AND "yoga retreat".
*   **Logic:** If a turn introduces a category not already represented in your draft answer (e.g., `workshops` vs `yoga`), it must be included unless explicitly negated.

## Rule 2: Broad-First Retrieval (Retriever Only)
For questions about consumption (movies, books, music), use broad category+verb patterns in the second pass rather than guessing specific titles not seen in the first pass.

*   **Incorrect Grep:** `<grep>inception|avatar</grep>` (Guessing titles).
*   **Correct Grep:** `<grep>movie|film|watched|seen</grep>` (Broad category).
*   **Trigger:** Use this if the first pass returned generic references (e.g., "saw a movie") but no specific titles.

## Rule 3: Shared Entity Validation
For "What X do both A and B like?" questions, if the initial broad grep (e.g., `dog|cat|animal`) returns mixed results, you **must** grep for each specific entity to verify dual endorsement.

*   **Scenario:** Broad grep finds `dog` and `turtle`.
*   **Validation Step:** Grep for `turtle`.
*   **Check:** Does Speaker A say "I like turtles"? Does Speaker B say "I like turtles"?
*   **Filter:** If Speaker B has `dog` as "allergic" or "stuffed animal only" but `turtle` as "I would get two", **turtle** is the answer. Do not output `dog`.

## Do NOT emit
- `organizing workshops` (if "yoga" is the only answer provided in a list of multiple activities)
- `dog` (as a shared interest if one speaker is allergic or only has a stuffed animal)
- Specific movie titles (in grep queries) unless explicitly named in the first evidence batch
- `not mentioned` (if distinct category evidence was retrieved but omitted)