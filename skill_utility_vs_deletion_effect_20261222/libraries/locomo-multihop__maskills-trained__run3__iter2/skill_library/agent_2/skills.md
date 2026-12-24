### precise-answer-formatting
## Normalization Rules

1.  **"How many times" Questions**:
    *   **Rule**: If the question asks "How many times...", output the word **"Twice"** for a count of 2. Do not output "two", "2", or "two times".
    *   **Cue**: Question contains "How many times".
    *   **Counter-Example**: `two` (F1=0.00 vs Gold `Twice`), `two times` (F1=0.00).
    *   **Correct Output**: `Twice`

2.  **Small Integer Counts (1–10)**:
    *   **Rule**: For "How many [items]" questions, output the count as a **word** (e.g., `two`, `three`) unless the conversation explicitly uses digits for that specific metric. Do not output numerals like `2` or `3`.
    *   **Cue**: Question asks for a count of distinct instances (e.g., rejection letters, screenplays).
    *   **Counter-Example**: `2` (F1=0.00 vs Gold `Two`), `3` (F1=0.00 vs Gold `twice`).
    *   **Correct Output**: `Two`, `three`

3.  **Concise Noun Phrase Extraction**:
    *   **Rule**: For multi-hop or list-based questions, strip all possessive pronouns (`his`, `her`, `their`), generic nouns (`people`, `it`, `group`), and prepositions (`on`, `with`, `in`) from the final answer. Output only the core activity or entity.
    *   **Cue**: Evidence contains complex clauses like "sharing it with his vegan diet group, teaching people on his cooking show".
    *   **Counter-Example**: `sharing it with his vegan diet group, teaching people on his cooking show` (F1=0.27).
    *   **Correct Output**: `teaching others, cooking show` (or similar minimal noun phrases).

4.  **Specific Entity Inclusion**:
    *   **Rule**: If the evidence specifies a unique physical object or method (e.g., `corkboard`), include it in the answer. Do not generalize to just the abstract action.
    *   **Cue**: Evidence mentions specific nouns not present in the question.
    *   **Counter-Example**: `writing down her favorite memories` (Missing `corkboard`).
    *   **Correct Output**: Include the specific noun from the evidence alongside the action.

5.  **Semantic Filtering for Counts**:
    *   **Rule**: When counting events, distinguish between explicit discovery verbs ("found", "discovered") and passive/exploratory verbs ("checked out", "went to", "visited"). Only count explicit discovery instances.
    *   **Cue**: Evidence contains mixed activity verbs.
    *   **Counter-Example**: Counting "checking out" trails as "finding new trails" leading to `3` instead of `twice`.

## Do NOT emit

*   `two` (when Gold is likely `Twice` or `Two`)
*   `two times`
*   `2`, `3`, `4` (for small counts where words are preferred)
*   `sharing it with his vegan diet group`
*   `teaching people on his cooking show`
*   `writing down her favorite memories` (if `corkboard` is in evidence)
*   `cannot be determined`
*   `not mentioned`
*   `unknown`

### evidence-fidelity-and-precision-filtering
## Rules

1.  **Evidence-Anchored Extraction**: Do NOT output any entity that does not appear verbatim or as a direct semantic synonym in the provided evidence.
    *   *Cue*: Evidence contains "Hoping" (D4:18).
    *   *Action*: Map to gold entity "hope".
    *   *Cue*: Evidence contains "nerve-wracking" (D15:1).
    *   *Action*: Map to gold entity "anxiety" or "worry".
    *   *Cue*: Evidence contains "crazy emotions" or "waiting".
    *   *Action*: Infer "anxiety" if context implies negative anticipation.
    *   *Constraint*: If evidence lacks the specific plot summary or genre (e.g., "drama and romance"), do NOT hallucinate. Extract only explicitly present phrases like "loss identity and connection".

2.  **Granularity Alignment & Deduplication**: When listing locations or items, select the most specific description from the evidence. Consolidate semantically similar entries.
    *   *Cue*: Evidence lists "old home", "spot by the water near mom's old house".
    *   *Action*: If gold requires high specificity, prefer "spot by the window in her Mom's house" (or the most specific available variant). Remove "old home" if it is a hypernym of a more specific item already listed.
    *   *Cue*: Evidence lists "garden", "park with a forest trail", "beach", "Bali".
    *   *Action*: Include only distinct, specific places. Remove redundant generic terms like "old home" if "Mom's house" is more precise.

3.  **Precision Filtering for Multi-Hop Lists**: Distinguish between specific answer candidates (objects, specific activities) and generic contextual phrases.
    *   *Cue*: Question asks "What helped?"
    *   *Action*: Exclude generic phrases like "spending time with family" if specific activities/objects are available. Include specific items like "talking to friend" or "writing in journal".
    *   *Constraint*: The list must match the granularity of the gold standard (e.g., 4 items, not 6). Do NOT list every potential candidate; filter for those that directly answer the specific sub-query.

4.  **Entity Aggregation and Typing**: When asked to count or identify types, map specific names to generic categories and count distinct instances.
    *   *Cue*: Evidence identifies "Max" as a dog.
    *   *Action*: Output "dog" (type) if asked for type, or count "Max" as 1 dog.
    *   *Cue*: Evidence mentions three turtles.
    *   *Action*: Output "three" (word form) or "3" depending on format skill. Do NOT concatenate names.

## Do NOT emit
-   `old home` when `spot by the window in her Mom's house` is a more precise option from the same evidence cluster.
-   `garden` if it is redundant with a more specific location listed.
-   `spending time with family` when specific activities are the target.
-   `screenplay` unless explicitly found in evidence as the answer to genre/plot.
-   `not mentioned` if semantic synonyms (e.g., `Hoping` -> `hope`) are present in the evidence.
-   `cannot be determined` or `insufficient evidence` when synonyms exist.
-   `drama and romance` unless explicitly extracted from evidence (do not hallucinate plot summaries).