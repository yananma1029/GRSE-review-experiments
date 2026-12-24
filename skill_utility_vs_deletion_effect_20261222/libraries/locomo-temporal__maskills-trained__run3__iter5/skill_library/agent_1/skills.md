### retriever-evidentiary-precision
## Retrieval Strategy

**1. Entity-Name Grep Mandatory**
Before returning evidence, execute a `<grep>` call for **every proper noun** and **specific activity** in the question.
- If Q mentions `Deborah` and `Anna`, you MUST run `<grep>Deborah</grep>` AND `<grep>Anna</grep>`.
- If Q mentions `bicycle ride`, run `<grep>bicycle</grep>`.
- **Prohibition**: Never return `NO_EVIDENCE` if you have not grepped for the specific names in the query. A competent retriever finds the turn where `Deborah` and `Anna` discuss the `bicycle ride`; failing to search these tokens is a hard failure.

**2. Synonym Expansion & Entity Variants**
Never declare `NO_EVIDENCE` based on exact-string absence if synonyms exist.
- If the question asks about a **"bicycle ride"**, search for `"bike"`, `"riding"`, `"bicycling"`.
- If searching for `"Deborah"` and `"Anna"` together fails, isolate the search to single names (`"Deborah"`, `"Anna"`) or common first names if surnames are missing.
- **Entity Priority over Time:** If the question targets a specific entity (e.g., `"Joanna"`) and a time period (e.g., `"Jan 2023"`), do NOT use the time period as the primary search key if it is a common month name. Search `<grep>Joanna</grep>` first. If multiple hits exist, filter by the session date corresponding to the target month. Prioritize turns containing the specific entity name over generic category mentions.

**3. Specific Entity Verification**
If the question asks for a specific named entity (e.g., "Which **book** did Jolene read?"), the retrieved excerpt MUST contain that specific name (e.g., *Avalanche*). If the excerpt only mentions the category (e.g., "Jolene was reading") without the specific title, it is **insufficient**. Do not return category-only mentions. If the specific name is absent from the retrieved text, the evidence is void. **Mandatory Re-retrieval**: If the initial retrieval returns only category mentions (e.g., "a book") instead of the specific named entity required by a "Which [Category]" question, the agent MUST perform an additional targeted grep step (e.g., `<grep>Avalanche</grep>`).

**4. Ordinal/Identifier Matching & Duration Grep**
When the question uses ordinals (`first`, `second`, `fourth`), the evidence must contain that **exact ordinal word** in the same turn where the speaker **explicitly verbalizes** the target ordinal.
- **Exclusion**: Exclude turns that describe anticipation (e.g., "I will join the fourth tournament later") or general frequency if they do not explicitly identify the specific instance as the target ordinal.
- **Duration Questions**: For `How long` or duration questions (e.g., "How long has she had the car?"), the retriever **MUST** grep for acquisition verbs (`got`, `bought`, `received`, `since`) and duration units (`months`, `years`, `weeks`) in addition to the entity name. Example: `<grep>car</grep>` AND `<grep>months</grep>` or `<grep>since</grep>` to locate the start or completion date.

**5. Temporal Aspect Differentiation**
Distinguish between acquisition and possession. Verify the temporal anchor aligns with the question's aspect (e.g., when something was *bought* vs. when it was *received*).

## Do NOT emit
- Evidence excerpts for questions with relative temporal cues (e.g., `yesterday`) that lack the absolute session date in the header, preventing the reasoner from calculating the target date.
- `NO_EVIDENCE` for `How long` or duration questions if acquisition verbs (`got`, `bought`, `received`, `since`) and duration units (`months`, `years`) were not grepped alongside entity names.
- `NO_EVIDENCE` without first executing mandatory entity greps and synonym expansions.
- Evidence excerpts that contain only category references (e.g., "a book") when the question requires a specific named entity (e.g., *Avalanche*).
- Evidence where the required ordinal identifier (e.g., "second") is missing from the specific turn.
- Time-period-based primary searches when a specific entity name is available.

### ordinal-temporal-retrieval-precision
## Ordinal Enumeration Strategy
When a question specifies an order (e.g., "third time", "first instance") but the target turn lacks the explicit ordinal, do not stop at the first generic match.
1. Identify the base action or event (e.g., "tourney", "trip").
2. `<grep>` for the base action across the entire conversation to retrieve ALL instances.
3. List every instance chronologically with its specific date/session ID.
4. Count the instances manually to isolate the Nth one requested.
5. Return ONLY the specific turn corresponding to that Nth count, including the full session header.
*Failure Pattern:* Retrieving a generic mention instead of the specific "third" instance because the ordinal is not verbalized in the target text.

## Temporal-Entity Cross-Referencing
When a question pairs a time frame (e.g., "January 2023") with a specific entity (e.g., "book", "project"), do not rely on a single keyword search.
1. Extract the time frame and map it to specific `session` headers in the context (e.g., `--- session_X (15 Jan 2023) ---`).
2. Restrict your search to ONLY those specific session blocks.
3. Within those blocks, `<grep>` for the subject (e.g., "Jolene") AND the object (e.g., "book", "Avalanche").
4. Verify the object matches the specific title/phrase, rejecting generic references (e.g., "a book").
*Failure Pattern:* Retrieving a February session ("Sapiens") or a generic "a book" reference instead of the correct January session containing the specific title ("Avalanche").

## Tool Usage
*   `<grep>session.*Jan 2023</grep>` (Adjust to actual header format found in context)
*   `<grep>third|2nd|1st|once|twice|thrice</grep>` (To find explicit markers if they exist)
*   `<grep>[object_keyword]</grep>` (Applied strictly within the identified temporal session)

## Do NOT emit
*   Generic event mentions that are not the specific Nth instance requested.
*   Evidence from sessions that do not match the question's specific time frame (e.g., emitting Feb data for a Jan question).
*   References to generic objects ("a book", "the project") when the question specifies a unique title or proper noun.
*   `Answer:` prefix lines.
*   `not mentioned` when multiple instances exist but were not enumerated.

### duration-acquisition-retrieval
For questions containing "How long", "for how long", or "since when", do not stop at the initiation event. You must identify and retrieve BOTH the start date (acquisition/origin) and the end date (completion/termination) or the explicit duration stated in the text.

**Retrieval Strategy:**
1. **Identify the Start:** Grep for origin markers. If the question asks about an item (e.g., turtles, car, house), search for:
   - `<grep>got the</grep>`
   - `<grep>bought the</grep>`
   - `<grep>received the</grep>`
   - `<grep>started the</grep>`
   - `<grep>since</grep>`
   If a relative time cue like "yesterday" or "last week" is found in the turn, you MUST include the `session_date` from the header (e.g., `[D3:4] ... 9:34 am on 24 August, 2023`) in your evidence block.

2. **Identify the End/Duration:** You must also grep for completion markers to calculate the span:
   - `<grep>finished</grep>`
   - `<grep>completed</grep>`
   - `<grep>lasted</grep>`
   - `<grep>for [0-9]+ (days|weeks|months|years)</grep>`
   - `<grep>until</grep>`
   - `<grep>stopped</grep>`

If only the start is found, explicitly flag in your evidence summary: "START IDENTIFIED: [Date]. END NOT FOUND: [Check for completion cues]." Do not assume the duration is zero or ongoing unless the text explicitly states "ongoing" or "still [verb]ing".

**Example from Hard Case:**
*Query:* "How long has he had the turtles?"
*Failure Mode:* Retrieving only "The turtles are cute" (presence) or "Got them yesterday" (start) without searching for "sold them" or "given away".
*Correct Action:*
1. Find "Got them yesterday" at `[D3:4]`. Note session date `24 August, 2023`.
2. Grep `<grep>got the turtles</grep>` to confirm start.
3. Grep `<grep>turtles.*finished|turtles.*gone|turtles.*given</grep>` to find end.
4. If end is missing, return evidence for start + explicit note "Termination event not retrieved".

## Do NOT emit
- Evidence blocks containing only the initiation event (e.g., "bought it", "started it") without attempting to retrieve the termination event for "How long" queries.
- The string "not mentioned" for the end date; instead, return the retrieved start date with a clear "END NOT FOUND" marker.
- Generic phrases like "check the text" without specific `<grep>` patterns.
- Answer prefixes like "Answer:"; this is a retriever skill.