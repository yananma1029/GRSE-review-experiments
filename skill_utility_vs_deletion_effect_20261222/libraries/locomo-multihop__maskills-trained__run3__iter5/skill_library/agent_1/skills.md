### exhaustive-semantic-retrieval
## Trigger
Use when the question asks for a **count** (e.g., "How many times did Joanna receive a letter?"), a **list of distinct entities** (e.g., "Who passed away?"), or **multiple distinct actions/locations** (e.g., "What does she do with her memories?", "Where did she practice yoga?").

## Retrieval Protocol
1. **Multi-Keyword Grep:** Do not rely on a single keyword. If the question implies multiple components (e.g., "actions", "locations", "people"), execute separate greps for each component.
   *   *Example:* For "How many times did Joanna receive a letter?", grep for `letter`, `mail`, `post`.
   *   *Example:* For "Where did she practice yoga?", grep for `yoga` AND `beach`, `home`, `studio`, `park`.
2. **Exhaustive Scan:** Review **every** turn returned by the greps. Do not stop at the first few salient matches. Identify and retrieve **ALL** distinct instances.

## Semantic Entity Validation
Validate retrieved evidence against the specific subject and action in the query. When a question asks about actions performed **for** or **by** a specific subject (e.g., "gifts for Deborah", "inspired by Joanna"), perform a semantic validation pass on every retrieved turn before citing it as evidence.

**1. Subject-Ownership Check**
**1a. Semantic Equivalence Clause**
When the literal keyword is absent, validate semantic equivalents if the subject-ownership link remains intact.
*   **Failure Pattern:** Query: "What inspired Joanna?"
*   **Invalid Rejection:** Excluding evidence because the word "inspired" is missing, even though the text says "Joanna's imagination was triggered by stuff she sees."
*   **Valid Acceptance:** Accept "imagination", "motivation", "ideas", or "triggers" as valid semantic equivalents for "inspired" **only if** the subject (Joanna) is the experiencer.

## Do NOT emit
*   Answers based on the first few salient matches without an exhaustive scan.
*   Evidence cited without verifying the subject-ownership link.
*   Rejections based solely on the absence of literal keywords when semantic equivalents are valid.
*   Single-keyword greps for multi-component queries.

### semantic-query-decomposition
**1. Geo-Hierarchy Expansion**
When a query mentions a city (e.g., `Paris`, `Bali`), you MUST execute a secondary search for the parent country (`France`, `Indonesia`) or related geo-entities.
*   **Bad:** Searching only `Paris`.
*   **Good:** Search `Paris` AND `France`.
*   **Cue:** If evidence mentions `Bali`, check for `Thailand` or other countries in the same session context to ensure no sibling geo-entities are missed.

**2. Compound Query Decomposition**
For compound queries like `family and friends` or `skills Nate has helped others learn`, you MUST split the query into distinct search terms and execute independent searches for each.
*   **Pattern:** `family` ≠ `friends`. If the query says `family and friends`, you MUST search for `friend`, `buddy`, or specific friend names (e.g., `Karlie`) separately from `mother`, `father`, or `sibling`.
*   **Pattern:** `skills` ≠ specific verbs. For `skills... helped others learn`, search for the specific domain keywords (`gaming`, `high scores`, `tips`, `reset`) not just the generic `skills` or the most salient topic (e.g., `cooking`).

**3. Synonym & Hierarchy Mapping**
Do not rely on exact keyword matches for action verbs or outcome states.
*   **Victory Markers:** For `win` or `won`, also search for `first place`, `champion`, `gold`, `took top spot`.
*   **Hobby Markers:** For `hobbies` or `interests`, search for standard categories (`reading`, `traveling`, `cooking`, `sports`, `music`) across the entire conversation, not just explicit `love` statements about specific objects (e.g., `flowers`).

**4. Tool Enforcement**
You MUST use `<grep>` for every distinct keyword identified above.
*   **Example:**
    Query: "Where did they go?"
    Evidence Cue: `Paris`
    Action: `<grep>Paris</grep>` followed by `<grep>France</grep>`.
*   **Example:**
    Query: "Who died?"
    Evidence Cue: `family`
    Action: `<grep>family</grep>` AND `<grep>friend</grep>` AND `<grep>passed away</grep>`.

## Do NOT emit
*   `Answer:` prefix in retriever output.
*   Evidence citing only one component of a compound query (e.g., citing `family` death but ignoring `friend` death).
*   Retrieval results that miss the country-level context when a city is the primary cue.
*   Single-keyword searches for open-ended `skills` or `hobbies` queries (must use multi-keyword lists).