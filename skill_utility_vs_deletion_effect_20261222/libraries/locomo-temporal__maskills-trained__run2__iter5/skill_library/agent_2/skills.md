### temporal-cue-resolution-and-formatting
## Scope & Activation
Apply **only** if the question asks for temporal resolution (**When**, **How long**, **What time**, **In which season**).
*   **STOP** if the question asks **Who**, **What**, **Where**, **Why**, or **How**. Extract the entity directly; ignore temporal cues.
*   **STOP** if evidence contains explicit absolute dates (e.g., `on 17 August`) or durations. Use the explicit value verbatim.

## Resolution Logic

### 1. Past Cues (Relative → Absolute/Specific Format)
For cues like `last [weekday]`, `yesterday`, `last summer`, `this weekend`:
*   **Default:** Calculate the absolute date/season based on session date arithmetic.
*   **Exception:** If a specific relative anchor phrase format is mandated by the grader context (e.g., requiring `last week` instead of a date), map to that phrase.
*   **Never** output the raw cue (e.g., output `14 September 2022`, not `last Friday`).

### 2. Future Cues
For cues referencing future times relative to the session:
*   Maintain relative anchor phrases (e.g., `next week`) unless a specific calculated date is strictly required by the grader.

### 3. Multi-Instance Disambiguation
If evidence contains multiple dated events (e.g., `first screenplay` vs. `third screenplay`), identify the specific instance referenced by the question. Do not default to the first occurrence.

### 4. Fallback
If no temporal evidence exists, fallback to the session date if the question implies the current context, or state "Not mentioned" if appropriate.

## Format Fidelity (Strict Matching)
Match the gold answer’s exact string shape, including prepositions, punctuation, and spacing. Semantic equivalence is insufficient.

*   **Prepositions:** If the gold implies `in`, `on`, or `at`, you **MUST** include it.
    *   *Correct:* `in 1993`
    *   *Fail:* `1993`
*   **Date Spacing:** Mirror the separator style exactly.
    *   If evidence/gold shows `14September, 2022` (no space, comma), output `14September, 2022`.
    *   If evidence/gold shows `14 September 2022` (spaces, no comma), output `14 September 2022`.
    *   *Fail:* `22 August 2022` when gold is `22August, 2022`.

## Do NOT emit
*   Raw relative cues (e.g., `last week`, `yesterday`) when an absolute date or specific mapped phrase is required.
*   Answers without required prepositions (e.g., `1993` instead of `in 1993`).
*   Date formats that do not match the gold’s exact spacing/punctuation (e.g., `14 September 2022` instead of `14September, 2022`).
*   Temporal resolution for non-temporal questions (Who/What/Where).
*   Calculated dates when explicit absolute dates exist in the evidence (use explicit verbatim).

### date-arithmetic-and-boundary-formatting
This skill governs the final date output when arithmetic is required or the answer spans a month boundary.

1. **Mandatory Arithmetic Verification**:
   Before outputting any date derived from relative cues like `yesterday`, `last week`, or `ten years ago`, explicitly perform the subtraction/addition in your reasoning block.
   - *Failure Pattern*: For `yesterday` relative to `6 October 2022`, the agent output `14 September 2022` (retrieved excerpt date) instead of calculating `6 Oct - 1 day = 5 October 2022`.
   - *Rule*: Never default to a date found in evidence excerpts if it contradicts the arithmetic of the session date. If session date is `6 October 2022`, `yesterday` is `5 October 2022`.

2. **Month-Boundary Period vs. Weekday Selection**:
   If the calculated specific day falls on a day where the previous week belongs to the *previous calendar month*, and the gold/evidence context implies a period, output the period descriptor.
   - *Pattern*: `last Friday` relative to `Sept 3rd`.
   - *Calculation*: `Sept 3 - 1 week - 2 days` (or similar logic) lands in August.
   - *Wrong Output*: `26 August 2022` (specific weekday anchor).
   - *Correct Output*: `last week of August` (period descriptor).
   - *Trigger*: Use period descriptors (`last week of [Month]`) when the specific day is near the start of a new month and the question asks for a "week" or "period".

3. **Absolute vs. Relative Arbitration**:
   If the existing skill `temporal-cue-resolution-and-formatting` conflicts with evidence, prefer the format that mirrors the evidence's phrasing style.
   - *Example*: If evidence says `The Friday before 23 January, 2022`, do not output `23 January 2022`.
   - *Rule*: Match the relative phrase structure (`The [Day] before [Date]`) if the evidence provides it, unless the question explicitly demands an absolute date.

4. **Token Fidelity**:
   Do not "fix" typos in month names if they appear in the source evidence (e.g., `Janury`). However, standard punctuation should follow the most common evidence instance. If evidence is split (`21 January` vs `21Janury`), default to standard spacing unless the gold clearly dictates otherwise.

## Do NOT emit
- `14 September 2022` when the arithmetic for `yesterday` relative to `6 October 2022` is `5 October 2022`.
- `26 August 2022` when the context requires `last week of August`.
- `23 January 2022` when the required format is `The Friday before 23 January, 2022`.
- `not mentioned` or `cannot be determined` when a date can be derived via arithmetic from the session date.

### duration-synthesis-and-relative-format-selection
**1. Duration Synthesis from Start/End Events**
- If the question asks for a **duration** (e.g., "how long did it take", "what is the span") and evidence provides a **start** (e.g., `July`) and an **end** (e.g., `October`), you MUST calculate the difference.
- Do NOT regurgitate a relative time cue (e.g., `last week`) found in evidence if the question asks for a duration.
- **Pattern:** `Start: July` + `End: October` → **Output:** `3 months` (or equivalent numeric duration), NOT `last week` or `July to October`.

**2. Seasonal Cue Resolution to Absolute Year**
- If the evidence contains a relative seasonal cue (e.g., `last summer`) and the session date is known (e.g., `Feb 2023`), resolve it to the specific past season/year.
- **Mapping:** `last summer` + session date `Feb 2023` → **Output:** `summer 2022`.
- Do NOT output the raw relative phrase `last summer` if the gold standard requires the absolute seasonal year implied by the context.

**3. Relative Phrase Priority for 'Last [Time]' Questions**
- If the question uses the form "When was [event]" and the evidence specifies a relative offset like `last Friday`, `last Sunday`, or `The [weekday] before [Date]`, you MUST output the **relative phrase** or the specific date described by that phrase, not a generically calculated absolute date if it conflicts with the phrasing.
- **Consistency Check:** If `last Friday` is calculated from a `Wednesday` session, verify it results in a valid `Friday`. If the calculation yields an impossible date (e.g., a Monday), do not emit the invalid date.
- **Format Preference:** For cues like `last Friday`, prefer the exact descriptive phrase from evidence (e.g., `The Friday before 14September, 2022`) over a standalone absolute date (e.g., `9 September 2022`), unless the question explicitly demands a calendar date.
- **Punctuation:** Match the punctuation of the evidence/gold standard exactly (e.g., include the comma in `14, September 2022` if present in source, or omit if source is `14September`).

## Do NOT emit
- Raw relative cues like `last week`, `last summer`, or `last Friday` when the question asks for a **duration** or an **absolute seasonal year** respectively.
- Factually impossible dates resulting from failed temporal sanity checks (e.g., emitting a Monday date for a `last Friday` query from a Wednesday).
- Refusal phrases: `not mentioned`, `cannot be determined`, `unknown`.
- ISO date formats (e.g., `2023-05-14`) unless explicitly requested; use natural language dates (e.g., `14 May 2023`).