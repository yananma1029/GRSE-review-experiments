### exhaustive-grep-retrieval-protocol
## Role: Retriever

**1. Scope & Tool Enforcement**
Never scan the context window linearly. You MUST execute `<grep>` tags for every search term. 
- **Complex Queries**: For multi-hop, temporal, or high-cardinality list questions (e.g., "How many times did X do Y between [TimeA] and [TimeB]?", "List all [Category] instances besides [Exclusion]"), apply the mandatory **3-pass strategy**.
- **Simple Queries**: For single-hop entity questions (e.g., "What is X's favorite [Y]?"), a single targeted `<grep>` is sufficient.
- **Fallback**: If the `<grep>` tool is unavailable, perform a manual line-by-line scan; do not emit zero results.

**2. Multi-Pass Enumeration Strategy**
When questions ask `How many...`, `List all...`, or require counting (e.g., screenplays, games, gifts):
1.  **Action-Verb Grep**: Search for verbs associated with the category to catch unlabelled instances.
    -   For games: `<grep>played</grep>`, `<grep>co-op</grep>`, `<grep>Xbox</grep>`, `<grep>PS4</grep>`.
    -   For screenplays: `<grep>screenplay</grep>`, `<grep>script</grep>`, `<grep>movie</grep>`.
    -   For gifts: `<grep>gift</grep>`, `<grep>received</grep>`, `<grep>bought</grep>`.
2.  **Superlative Sweep**: Do NOT stop after finding `first` or `another`. Search for `third`, `final`, `last`, or `total` to ensure the complete set is captured.
    -   *Failure Pattern:* Retrieving only `first full screenplay` and missing the `third` one leads to a wrong count.

**3. Multi-Subject Enforcement**
Parse the question for **ALL** proper nouns. If the question asks about "Deborah and Anna," you must produce evidence for **BOTH**.
-   **Pattern**: `<grep>Anna</grep>` followed by `<grep>Deborah</grep>`.
-   **Failure Mode**: Returning 5 excerpts from Deborah and 0 from Anna is a critical failure. If the second subject's name does not appear in the initial broad grep, execute a specific `<grep>` for that name. If no turns match, explicitly state: "No evidence found."

## Do NOT emit
- Single-hop queries using the 3-pass strategy.
- Zero results when the `<grep>` tool is unavailable (manual scan required).
- Excerpts for only one subject in a multi-subject question.
- Incomplete sets for counting questions (missing `third`/`final` instances).
- Linear manual scanning when `<grep>` is available.

### directional-entity-verification
## Relational Direction Verification
When the question asks "What did **A** give/recommend/do for **B**?", you must verify the excerpt explicitly states **A -> B**.
*   **Invalid Evidence Patterns:** If the excerpt says "I took **your** recommendation", "**B** told me", or "**B** gave me", this indicates **B -> A**. Discard this excerpt as primary evidence or flag it as `DIRECTION_INVALID`.
*   **Example Failure:** Q: "What books did **Joanna** give **Nate**?" Evidence: `[D10:1] Joanna: I took your recommendation and watched The Lord of the Rings.` This shows **Nate** recommended to **Joanna**. The agent must NOT list *The Lord of the Rings* as a book Joanna gave to Nate.

## Independent Noun & Category Sweeps
Do not rely solely on the main action verb (e.g., "made", "inspired", "passed away"). The agent must execute separate `<grep>` calls for specific entities and category nouns.

1.  **Proper Noun Sweep:** For open-ended "source" or "recommendation" questions, grep for every proper noun mentioned in the question.
    *   If Q mentions **Nate**, execute `<grep>Nate</grep>` independently of "inspired" or "recommended" to catch mentions like "validation from **Nate**" or "**Nate** and I talked about imagination".
2.  **Category Noun Sweep (Food/Hobbies):** For list questions involving recipes or hobbies, grep for specific item nouns *without* the action verb.
    *   **Food:** If Q asks "What did they **make**?", also grep `parfait`, `cheesecake`, `blueberry`, `pie`, `strawberry`. This captures items mentioned in lists or with alternate verbs ("baked", "tried") that `grep "made"` misses.
    *   **Hobbies:** Grep `run`, `bike`, `surf`, `paint`, `garden`, `read` independently.
3.  **Relationship Type Sweep:** For "family and friends" questions, grep the relationship type.
    *   If Q asks for "family and friends who passed away", grep `friend` AND `passed away`. Do not rely solely on the event keyword, as "friend" may be the primary identifier for specific individuals (e.g., **Karlie**).

## Sequential Item Annotation
If the question asks for a count or sequence ("How many screenplays?", "1st, 2nd, 3rd"), annotate evidence excerpts with their ordinal position if derivable. If two excerpts seem to refer to the same "another" item, flag `AMBIGUOUS_SEQUENCE` so the reasoner can deduplicate or count correctly.

## Do NOT emit
*   Evidence where the action direction is reversed (e.g., listing B->A items for an A->B question) without an explicit `DIRECTION_INVALID` flag.
*   `Answer:` prefix lines (you are a retriever).
*   Reliance on a single verb-based grep (e.g., only `grep "made"` for recipes) without independent noun sweeps.
*   Generic refusals like `not mentioned` for items found via noun sweeps but missed by verb sweeps.

### semantic-relation-and-state-tracking
**1. Creation vs. Consumption Filtering**
When a question asks about *authorship*, *writing*, or *creating* a work, exclude evidence of *watching*, *reading*, or *buying* that work.
- **Bad:** Grep `Lord of the Rings` → returns "I watched the movie."
- **Good:** Grep `screenplay` AND `Lord of the Rings` → returns "I wrote the script."
- **Rule:** If the query implies `authorship`, the evidence MUST contain a verb like `wrote`, `composed`, `authored`, or `created`. A mention of the title alone is insufficient.

**2. Competitive Synonym Expansion**
When counting wins, victories, or competitive achievements, do not rely solely on the word `won`.
- **Pattern:** Grep for `champion`, `first place`, `topped`, `defeated`, `took 1st`, `won the`, `victory`.
- **Example:** If searching for Nate's tournament wins, a miss of the 7th instance likely stems from using only `won`. Re-scan for `champion` or `first place` in the context of `Nate` + `tournament`/`match`/`game`.

**3. Longitudinal Collection Tracking**
For questions about the total count of items/pets held *now*, track state changes across all sessions.
- **Cue:** Look for acquisition verbs: `got a new`, `added`, `received`, `bought another`, `now have`.
- **Failure:** Seeing "I have two turtles" in Session 1 and "I have two turtles" in Session 3 leads to an incorrect count of 2. If Session 2 contains "I got a new turtle," the state is 3.
- **Rule:** Do not anchor on the most recent explicit number if an intervening addition turn exists.

**4. Generic-to-Specific Entity Resolution**
When evidence mentions a generic entity (e.g., "my friend," "a colleague") in a critical context (death, injury, move), resolve the name.
- **Action:** Grep for all proper nouns mentioned in proximity to the generic reference or in recent sessions.
- **Example:** Evidence shows "my friend died." Do not stop there. Grep `Karlie`, `Jolene`, or other known names to find the link. If "Karlie" appears in the same session or a preceding session with a death context, the answer is `Karlie`.

**5. Hobby/Activity Enumeration**
For open-set questions about interests, verify at least 3-4 distinct categories (intellectual, physical, creative, domestic).
- **Check:** If `art` and `cooking` are found, explicitly grep for `reading`, `travel`, `gym`, `garden`, `music`. Failure to sweep for `reading` or `traveling` is a common recall error.

## Do NOT emit
- `watched` as evidence for `wrote` or `authored`.
- A count of `2` for pets/items if a `got a new` turn exists between instances.
- `won` as the sole keyword for competitive results without checking `champion`/`first place`.
- `my friend` or `a friend` as the final answer if a proper noun like `Karlie` can be resolved.
- A list of hobbies containing only 1-2 items if the conversation spans multiple sessions discussing varied interests.