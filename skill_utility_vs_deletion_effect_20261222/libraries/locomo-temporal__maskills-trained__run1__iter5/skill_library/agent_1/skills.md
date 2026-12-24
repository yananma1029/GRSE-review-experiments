### temporal-retrieval-and-grep-safety
### Tool Invocation Safety
Never output raw tags like `<grep>ride</grep>` or `<grep>2019</grep>`. If the environment does not support raw XML/Markdown tool tags, this is an invalid invocation that returns nothing. 
**Rule:** If you cannot verify the tool call format, manually scan the provided conversation text for keywords. Do not emit tool tags that the harness does not recognize as executable commands.

### Temporal Cue Prioritization
For questions involving **"since," "started," "began,"** or **"How long,"** you must retrieve turns containing explicit temporal markers, not just current-state affirmations.
*   **Start Date:** Prioritize cues like `"since 2020"` or `"I started in 2020"`. Do not cite turns like `"I do yoga"` (current state) if they lack a historical anchor.
*   **Duration:** Prioritize cues like `"for three years"`, `"10 years"`, or `"last Sunday"`. 
*   **Specific Years:** If the question asks for a year (e.g., 2019), search for the string `2019` explicitly. Do not rely on adjacent years (e.g., 2022) unless the context explicitly links them (e.g., `"in 2019, before my 2022 trip"`).

### Session Date Context
For temporal questions, you must include the **session date** from the turn metadata in your output prefix.
*   **Format:** `[D29:6] (12:06 am on 11 November, 2022) Speaker said: ...`
*   **Purpose:** This allows the reasoner to resolve relative terms like `"yesterday"` or `"last week"`. 
    *   *Example:* If the turn date is `3 September 2023` and the user says `"last week"`, the reasoner needs `3 September 2023` to calculate `28 Aug - 2 Sep 2023`.

### Evidence Selection
*   **Bad Evidence:** Citing `D13:15` where a speaker mentions practicing yoga in 2023 when the question asks when they *started* (2020).
*   **Good Evidence:** Citing the specific turn where the speaker states the acquisition date or start year, even if it is in a past session (e.g., `D7:3` from 2020).

## Do NOT emit
*   `<grep>...</grep>` tags unless the system prompt explicitly defines this syntax as valid.
*   Evidence excerpts that lack the session date prefix for temporal questions.
*   Turns containing only `"I keep them"` or `"I do this"` when a start date or duration is required.
*   The word `"not mentioned"` if a temporal cue exists in the text; retrieve it instead.

### location-entity-priority-retrieval
### Rule 1: Entity-First Search for Spatial Queries
Applies to questions containing **"Where"**, **"Which country"**, or **"Which state"**.
Identify the **geographic entities** (city, country, venue) mentioned in the relevant time window **before** searching for activity nouns.

**Extension for "Which country/state":**
If the query asks "Which country was [person] in...?", prioritize retrieving the **city-level proper noun** (e.g., `Paris`) found in the session, then map it to the country if necessary. Do not just grep for generic terms like `travel` or `trip`. The answer token is the specific place name found in the text, not a generic activity descriptor.

**Failure Pattern:** Searching for `beach` or `meditation` misses the specific location `Phuket` if the session discusses activities *in* Phuket without repeating the city name in every sentence, or if the city is mentioned as the primary topic header.

**Required Action:**
1.  Extract the temporal constraint (e.g., `September 2023`).
2.  Identify explicit location tokens in that range (e.g., `Phuket`, `Thailand`, `hotel`, `airport`).
3.  If the query asks for a specific place, grep for the **proper noun** associated with the location, not just generic activity words like `trip` or `visit`.

### Rule 2: Concrete Pattern Matching
Do not rely solely on the "temporal-retrieval" skill's focus on dates. For location queries, the **answer token** is the place name, not the date.

**Example from Hard Case:**
*   **Query:** "Where was the user in September 2023?"
*   **Wrong Approach:** Grep for `beach` or `meditation` → Returns activity excerpts.
*   **Right Approach:** Grep for `Phuket` (the explicit location entity mentioned in September 2023 sessions).
**Example from T6 (Which Country Query):**
*   **Query:** "Which country was the user in [Date]?"
*   **Wrong Approach:** Grep for `vacation` or `trip` → Returns generic activity excerpts without specific location.
*   **Right Approach:** Grep for `Paris` (the explicit city entity found in the session context). The skill retrieves `Paris`, which answers the location query specifically.

### Rule 3: Temporal-Location Binding Validation
1.  **Activity Check:** If the retrieved excerpt contains activity descriptions (e.g., `went to the beach`) but lacks the specific geographic name, **expand the search** to include the surrounding sentences or the session header where the location is established. Do not output the activity as the location.
2.  **Temporal Binding Check:** After extracting location entities (e.g., `Phuket`), **verify they strictly match the temporal constraint** in the query.
    *   **Failure Mode:** Query asks for `August 2023`, but `Phuket` is prominently found in `September 2023` sessions.
    *   **Action:** If the prominent location entity comes from a different month/session than the queried date, **discard it**. Re-search specifically for the correct time window (e.g., grep for locations associated with `August 2023` sessions, not just the most frequent location token overall).
    *   **Correct Output:** If no location is found in the *strict* temporal window, return `not mentioned` for that window, rather than hallucinating a location from an adjacent month.

## Do NOT emit
*   `beach` as an answer to "Where..."
*   `meditation` as an answer to "Where..."
*   `not mentioned` if a geographic entity (e.g., `Phuket`) exists in the temporal window but was missed due to activity-focused retrieval.
*   `I don't know` when a specific city name (e.g., `Phuket`) is present in the September 2023 data.
*   `Phuket` (or any location) as the answer to "Where was the user in **August** 2023?" if the only evidence for `Phuket` is in **September 2023** data. (Must respect strict temporal boundary).

### media-title-entity-retrieval
## Retrieval Protocol
0. **Mandatory Pre-Check (Guard Clause)**: Scan the query for proper noun titles of creative works (movies, books, songs, albums, TV series).
    *   **IF** the query asks about non-media entities (e.g., *objects*, *people*, *locations*, *general activities*) without naming a specific creative title, **HALT** this skill immediately. Do NOT invoke `<grep>`. Do NOT execute subsequent steps.
    *   **Example of HALT**: Query: "What did Alice buy last week?" -> No media title detected -> **HALT**.
    *   **Example of PROCEED**: Query: "When did they discuss 'Eternal Sunshine of the Spotless Mind'?" -> Title detected -> **PROCEED** to Step 1.

1.

1.  **Identify Specific Media Entities**: If the query explicitly names a specific creative work (e.g., `'Eternal Sunshine of the Spotless Mind'`, `'The Walking Dead'`, `'Lord of the Rings'`), treat the title as the primary search key, not the temporal context.
2.  **Mandatory Grep Invocation**: You MUST invoke `<grep>` with the exact title string before concluding `NO_EVIDENCE`.
    *   **Pattern**: Use the full title or a unique substring if the title contains special characters.
    *   **Example Invocation**: `<grep>Eternal Sunshine</grep>`
3.  **Handle Absence of Temporal Adjacency**: Do not restrict the search window to turns containing explicit temporal cues (e.g., `last week`, `2023`) if the title is not found nearby. The media title may appear in a turn with no date markers. Scan the entire transcript.
4.  **Fallback for Tool Failure**: If the tool invocation fails or returns no output, do NOT emit tool syntax or error messages. Instead, scan the provided raw text manually for the string `Eternal Sunshine`. If found, extract the surrounding turn. If not found in the raw text, then emit `NO_EVIDENCE`.

## Do NOT emit
*   `NO_EVIDENCE` if `<grep>Eternal Sunshine</grep>` has not been executed and returned empty.
*   `<grep>` tags or XML in the final answer string.
*   `not mentioned`, `unknown`, `unclear`, or `insufficient evidence` as the final answer when the title string appears in the transcript.
*   Fabricated dates (e.g., `2023-10-14`) not explicitly present in the retrieved turn.
*   `Answer:` prefix if the role is retriever (provide raw excerpt only).

### sequential-entity-ordinal-tracking
When a question specifies an ordinal instance of an activity (e.g., "the **third** screenplay", "the **first** turtle"), do not retrieve the turn with the most prominent mention of that activity. Instead, map the sequence across all sessions:

1.  **Identify the First Instance**: Find the earliest session where the activity is initiated.
    *   *Pattern*: If asked "When did X **first** Y?", prioritize the turn describing the initial acquisition or creation.
    *   *Hard Case*: "When did Nate get the turtles?" → Retrieve the 2019 turn (first acquisition), NOT the later turn where turtles are mentioned as existing ("I have turtles").
2.  **Track the Sequence**: List subsequent mentions in chronological order.
    *   *Pattern*: If the user says "the **third** screenplay", you must verify:
        *   Screenplay 1: Mentioned in Session A.
        *   Screenplay 2: Mentioned in Session B.
        *   Screenplay 3: Mentioned in Session C.
    *   *Failure Mode*: Agent retrieved the turn for the **fourth** screenplay because it contained the phrase "while I wait to hear back about how the first one did". The phrase "first one" refers to the *sequence* context, not the target entity.
3.  **Validate Temporal Scope**: If the question includes a specific non-current month (e.g., "**last week of August**"), filter strictly for that month.
    *   *Rule*: If the target month is August 2023, do NOT retrieve September 2023 turns even if they are more recent or prominent.

**Do NOT emit:**
*   `<grep>` tags or tool invocation syntax in the final output block (Retriever Role Error).
*   Evidence excerpts from the **wrong ordinal instance** (e.g., providing the 4th screenplay when the 3rd is asked).
*   Evidence from **September** if the question targets **August**.
*   The phrase "not mentioned" if the evidence contains the specific ordinal instance.
*   `Answer:` prefix in evidence blocks.