### exhaustive-occurrence-retrieval
### Trigger Patterns
Use this skill when the question asks for a **count** (e.g., "How many times did Joanna receive a letter?"), a **list of distinct entities** (e.g., "Who passed away?"), or **multiple distinct actions/locations** (e.g., "What does she do with her memories?", "Where did she practice yoga?").

### Mandatory Retrieval Protocol
1.  **Multi-Keyword Grep:** Do not rely on a single keyword. If the question implies multiple components (e.g., "actions", "locations", "people"), execute separate greps for each component.
    *   *Example:* For "How many times did Joanna receive a letter?", grep for `letter`, `mail`, `post`.
    *   *Example:* For "Where did she practice yoga?", grep for `yoga` AND `beach`, `home`, `studio`, `park`.
2.  **Exhaustive Scan:** Review **every** turn returned by the grep. Do not stop after the first 2-3 matches.
    *   *Hard Case Failure:* Agent missed the second letter because it only cited D14:1 and D14:5. It must scan for **all** occurrences of `letter` across the entire document range.
    *   *Hard Case Failure:* Agent missed "corkboard" for memories. Grep for `memories` must retrieve the turn containing "Hangs them on a corkboard" alongside "writes themin a notebook".
3.  **Entity Specificity:** Distinguish between specific named entities and generic categories.
    *   *Hard Case Failure:* Agent missed "friend Karlie" when listing who passed away. Grep for `passed away` OR `died` must be scanned for ALL subjects, not just "mom" or "dad".
    *   *Hard Case Failure:* Agent included "chocolate and vanilla swirl" (ice cream) as a dessert. Prioritize explicit food items (e.g., `mousse`, `cake`) over flavor descriptors unless the context explicitly frames them as the dessert in question.

### Tool Usage
*   `<grep>letter</grep>`
*   `<grep>corkboard</grep>`
*   `<grep>passed away</grep>`
*   `<grep>yoga</grep>`

**Action:** List every unique turn ID `[D#:x]` that contains a valid instance of the event. If the count is 2, you must have evidence for **both** instances. If you only find 1, grep for synonyms or related terms again.

## Do NOT emit
*   Retrieval results containing only the "first" or "most salient" instance when multiple exist (e.g., omitting the second `letter` or the `corkboard` action).
*   Answers implying a count of 1 when the ground truth is 2 due to missed secondary occurrences.
*   Generic summaries that omit specific entities like "friend Karlie" or locations like "mother's old home".
*   Flavors (e.g., "vanilla swirl") retrieved as if they were distinct food items when the question asks for specific desserts.

### semantic-entity-validation
When a question asks about actions performed **for** or **by** a specific subject (e.g., "gifts for Deborah", "inspired by Joanna"), perform a semantic validation pass on every retrieved turn before citing it as evidence.

**1. Subject-Ownership Check**
For each candidate entity, verify the grammatical and contextual link to the subject.
*   **Failure Pattern:** Query: "What gifts did Deborah receive?"
*   **Invalid Evidence:** "Jolene bought a console for her partner."
*   **Reason for Rejection:** The console was bought by Jolene *for her partner*. It was not bought for Deborah, nor by Deborah. "Console" is a keyword match for "item", but it fails the ownership filter.
*   **Valid Evidence:** Only include items where the verb and object explicitly link to the subject (e.g., "sent to Deborah", "bought for Deborah").

**2. Action-Outcome Disambiguation**
Distinguish between *participating* in an event and *achieving* a specific outcome.
*   **Failure Pattern:** Query: "How many tournaments did [Person] win?"
*   **Invalid Evidence:** Turns mentioning "attended", "participated in", or "played in" without explicit victory markers (e.g., "won", "first place", "victor").
*   **Rule:** If a turn describes attendance but lacks explicit victory semantics, exclude it from the "wins" count. Do not infer victory from participation.

**3. Implicit Relation Expansion**
For queries about origins or causes (e.g., "inspired by", "influenced by"), do not rely solely on the literal keyword "inspired".
*   **Pattern:** Search for explicit citations of **people** ("Nate", "people she knows"), **internal states** ("validation", "imagination"), and **external objects** ("stuff she sees").
*   **Example:** If the text says "Joanna sees stuff that triggers her imagination," this is valid evidence for inspiration sources, even without the word "inspired".

**4. Contextual Thematic Inspection**
For queries about rejected/failed attempts (e.g., "rejected screenplays"), inspect the surrounding context for the specific thematic content (e.g., "drama/romance", "loss/identity").
*   **Rule:** If the keyword "rejected" appears, scan the adjacent sentences for the plot description. Do not cite the rejection turn unless the specific thematic content requested in the query is present in that immediate context.

## Do NOT emit
*   Evidence where the subject of the action is a third party (e.g., Jolene) when the query asks about the target (Deborah).
*   Counts of "participated in" or "attended" for queries asking for "won" or "completed".
*   Citations of "console" as a gift for Deborah if the text says it was for Jolene's partner.
*   `Answer:` prefix lines (retriever role only).
*   Speculative links where the semantic relationship is not explicit in the text.