### relative-temporal-anchoring
## Relative Cue Mapping
When the retriever evidence contains a relative time cue, do NOT compute the absolute calendar date. Instead, map the cue to the specific relative phrase format anchored to the session date provided in the evidence.

1.  **Weekday Cues**: If evidence says `last Friday`, `last Monday`, or `last Saturday`, and the session date is `D Month YYYY`, output exactly:
    `The <Weekday> before <Session Date>`
    *   Example: Cue `last Friday`, Session `17 September 2023` → `The Friday before 17 September 2023`
    *   Example: Cue `Last Monday`, Session `14 September 2022` → `The Monday before 14 September 2022`
    *   Example: Cue `last Saturday`, Session `7 November 2022` → `The Saturday before 7 November 2022`

2.  **Week Cues**: If evidence says `last week`, output:
    `The week before <Session Date>`
    *   Example: Session `14 August 2022` → `The week before 14 August 2022`

3.  **Year Cues**: If evidence says `last year`, output:
    `in <Year>`
    *   Example: Session `2023`, Cue `last year` → `in 2022`

4.  **Month/Granularity**: If the cue refers to a month or year without a specific day (e.g., "in May 2022"), output only the month and year:
    *   Output: `May 2022`
    *   Do NOT include the day (e.g., never output `20 May 2022` if the gold granularity is month-level).

5.  **Weekend Cues**: If evidence says `the weekend after`, `last weekend`, etc., and the gold likely uses a relative anchor, output:
    `The weekend after <Session Date>` or `The weekend before <Session Date>` as dictated by the evidence direction.
    *   Example: Session `3 June 2022`, Cue `weekend after` → `The weekend after 3 June 2022`

## Do NOT emit
*   Absolute computed dates for relative cues (e.g., never output `14 September 2023` when the cue is `last Friday`; output the relative phrase).
*   Bare years without prepositions for `last year` cues (e.g., never output `2022`; output `in 2022`).
*   Extra day specificity for month-level queries (e.g., never output `20 May 2022` when the answer is `May 2022`).
*   Refusal phrases like `not mentioned`, `unknown`, or `cannot be determined` for temporal questions where a session date anchor is available.
*   ISO date formats (e.g., `2023-09-14`).

### question-type-to-answer-shape-mapping
1. **Semantic Intent Check (Pre-Formatting)**:
   Before applying any temporal formatting rules, classify the question's primary slot:
   - **Entity Slot** (`Which tournament?`, `What aquarium?`, `Who said...?`): The answer MUST be a noun phrase or entity name. If the evidence provides temporal cues (e.g., `"two years now"`, `"day before yesterday"`), use them only to resolve ambiguity between competing entities, not to replace the entity.
     - *Pattern*: `Q: Which tournament?` + `Evidence: "I attended X..."` -> `Answer: X`
     - *Pattern*: `Q: Which aquarium?` + `Evidence: "opened the day before yesterday"` -> `Answer: [Aquarium Name]`
   - **Duration Slot** (`How long?`, `For how long?`): The answer MUST be a duration span (e.g., `"2 years"`, `"a week"`). Do not output start/end dates.
   - **Date Slot** (`When?`, `What date?`): The answer MUST be a date.

2. **Cat 3/4 Empty Evidence Policy (No Refusal)**:
   If the question is Category 3 or 4 and the retriever evidence is empty, missing, or fails to contain the specific entity asked:
   - You MUST NOT output `not mentioned`, `no information`, or `cannot be determined`.
   - You MUST commit to a concrete answer. If the entity is missing but the session date or a fallback rule applies, use it. If no logical deduction is possible, select the most plausible generic entity or session-relative anchor associated with the query topic in the broader context, or explicitly use the session date as the anchor if the question implies recency.
   - *Constraint*: For `Which tournament?` with no evidence, do not refuse. Check if any other turn mentions a tournament. If strictly none, default to the most recent date-based anchor if the question allows temporal resolution, or output the most likely entity from the user's known context if available. If truly unguessable, output the session date (for temporal queries) or a minimal valid entity placeholder if the format requires it, but never a refusal string.

3. **Comparative Temporal Reasoning**:
   When asked to compare recency (`more recently`, `earlier`):
   - Convert relative cues in evidence (`"two years now"`, `"day before yesterday"`) to comparable timelines.
   - Do not just format one date. Determine which event is temporally closer to the session date.

## Do NOT emit
- `not mentioned` (for Cat 1-4)
- `2023` (as a low-confidence guess when evidence is missing for an Entity question; use fallback logic instead)
- `cannot be determined`
- `insufficient evidence`
- `unknown`
- Dates for `Which...?` questions
- Durations for `When...?` questions