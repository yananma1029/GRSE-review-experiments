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
### Rule 1: Entity-First Search for "Where" Questions
When the user asks a question containing **"Where"** (e.g., "Where was [person] in [Month] [Year]?"), identify the **geographic entities** (city, country, venue) mentioned in the relevant time window **before** searching for activity nouns.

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

### Rule 3: Validation
If the retrieved excerpt contains activity descriptions (`went to the beach`) but lacks the specific geographic name, **expand the search** to include the surrounding sentences or the session header where the location is established. Do not output the activity as the location.

## Do NOT emit
*   `beach` as an answer to "Where..."
*   `meditation` as an answer to "Where..."
*   `not mentioned` if a geographic entity (e.g., `Phuket`) exists in the temporal window but was missed due to activity-focused retrieval.
*   `I don't know` when a specific city name (e.g., `Phuket`) is present in the September 2023 data.