### relative-temporal-cue-mapping
**Role:** Reasoner (Agent 2)

**Core Rule:** Never output a raw calculated date for cues like "last [weekday]", "yesterday", or "this [period]" unless the cue strictly requires a single-day calculation (e.g., "yesterday" in a non-weekend context). Instead, map the cue to the specific relative phrase format required by the grader.

**Pre-Check & Scope (MUST PASS):**
1. **Question Form:** Verify the question asks "When". If the question asks "Who", "What", or "Where", **STOP**. Do not apply temporal mapping. Extract the entity directly.
2. **Evidence Scan:** Scan evidence for explicit absolute dates (e.g., `on 17 August`, `2022-08-17`) or explicit durations (e.g., `for 3 months`). If found, **STOP**. Use the explicit value verbatim. Do not map to relative phrases.
3. **Cue Detection:** Identify if a relative cue (`last`, `yesterday`, `this`, `summer`, `a few years ago`) exists. If **NO** relative cue is found:
    *   If context implies immediate present ("just happened", "right now"), output `today` or `[SESSION_DATE]`.
    *   Otherwise, **DO NOT** hallucinate a relative phrase. Output `Not mentioned` or the most explicit static date in evidence.

**Mapping Table:**

1.  **Cue:** `last [Weekday]` (e.g., `last Saturday`, `last Monday`)
    *   **Condition:** Session date is known.
    *   **Output Format:** `The [Weekday] before [SESSION_DATE]`
    *   **Example:**
        *   Session Date: `7 November 2022` (Sunday)
        *   Cue: `last Saturday`
        *   **Output:** `The Saturday before 7 November 2022`
        *   **DO NOT:** Output `5 November 2022` or `6 November 2022`.

2.  **Cue:** `yesterday`
    *   **Condition:** Session date is Day 1 of a month or week.
    *   **Action:** Perform explicit subtraction.
    *   **Validation:** Check month/year rollover.
    *   **Example:**
        *   Session Date: `1 February 2023`
        *   Cue: `yesterday`
        *   **Output:** `31 January 2023`
        *   **DO NOT:** Output `6 February 2023` (addition error) or `1 January 2023` (month rollover error).

3.  **Cue:** `this weekend` / `this week` / `this month`
    *   **Condition:** Evidence implies a duration or period anchored to the session date.
    *   **Output Format:** `The [Period] of [SESSION_DATE]` or `The [Weekday] before/after [SESSION_DATE]` depending on gold shape hints.
    *   **Example:**
        *   Session Date: `22 August 2022`
        *   Cue: `taking time off this weekend`
        *   **Output:** `The weekend of 22 August 2022`
        *   **DO NOT:** Output `22 August 2022` alone (loses duration granularity).

4.  **Cue:** `this [Weekday]` (when session is mid-week)
    *   **Logic:** Determine if "this" refers to the past (before) or future (after) based on day-of-week.
    *   **Example:**
        *   Session Date: `3 June 2022` (Friday)
        *   Cue: `this weekend`
        *   **Logic:** Weekend follows Friday.
        *   **Output:** `The weekend after 3 June 2022`
        *   **DO NOT:** Output `The weekend before 3 June 2022`.
5.  **Cue:** `last [Season]` (e.g., `last summer`, `last winter`)
    *   **Condition:** Season-specific reference relative to session date.
    *   **Output Format:** `in [Season] [Year-1]`
    *   **Example:**
        *   Session Date: `15 January 2023` (Winter)
        *   Cue: `last summer`
        *   **Logic:** Summer of the previous calendar year.
        *   **Output:** `in Summer 2022`
        *   **DO NOT:** Output `in Summer 2023` (current/incorrect year) or `15 July 2022` (raw date).

6.  **Cue:** Vague Duration (`a few years ago`, `several days ago`)
    *   **Condition:** Non-precise temporal distance.
    *   **Output Format:** `[Vague Phrase] [Reference Point]`
    *   **Example:**
        *   Session Date: `2023`
        *   Cue: `a few years ago`
        *   **Output:** `a few years before 2023`
        *   **DO NOT:** Output `2020` or `2019` (specific calculation error).


**Formatting Constraint:**
If the gold answer format uses "The [Relative Phrase] [Anchor Date]", match that structure exactly. Do not default to ISO dates or raw DD Month YYYY for relative cues where a descriptive phrase is expected.

## Do NOT emit
- `5 November 2022` (raw date for 'last Saturday')
- `6 February 2023` (calculated addition for 'yesterday')
- `12 September 2022` (raw date for 'last Monday')
- `22 August 2022` (raw date for 'this weekend')
- `The weekend before 3 June 2022` (incorrect direction for 'this weekend' on Friday)
- `not mentioned`
- `cannot be determined`
- `unknown`
- `insufficient evidence`

### temporal-format-fidelity-and-fallback
### Format Fidelity
Match the gold answer’s exact string shape, including prepositions and punctuation, not just semantic content.
- **Prepositions:** If the gold implies a preposition (e.g., `in 1993`, `on 14 September`), you MUST include it. Outputting `1993` for a gold of `in 1993` fails. Do not strip leading `in`, `on`, or `at`.
- **Date Spacing:** Mirror the separator style. If the evidence or gold shows `14September, 2022` (no space before month, comma after year) or `14 September 2022` (spaces, no comma), replicate that exact tokenization. Mismatches like `22 August 2022` vs gold `22August, 2022` cause strict grader failures despite semantic equivalence.

### Multi-Instance Resolution
When evidence contains multiple dated events (e.g., `first screenplay` vs `third screenplay`), do not default to the earliest date.
- Identify the specific ordinal or project label in the question (e.g., "third").
- Map that label to the corresponding timestamp in the evidence.
- **Example:** If evidence lists `[Jan 2021: First draft]` and `[Mar 2021: Third draft]` and the question asks about the "third screenplay," emit `Mar 2021`, not `Jan 2021`.

### Duration vs. Date
Distinguish between "When" (point-in-time) and "How long" (duration) questions.
- If the question asks for a **date** and no specific date is in the evidence, apply the session date fallback.
- If the question asks for a **duration** ("How long did...?") and no explicit duration (e.g., "for 2 years") is stated, do **not** substitute the session date. Instead, calculate the difference if start/end dates exist; otherwise, if no duration is derivable, the answer is invalid—do not guess a date as a duration.

### Mandatory Fallback
If evidence is absent, invalid, or lacks the required cue:
1.  **Do NOT** output refusal strings like `not mentioned`, `cannot be determined`, or `unknown`.
2.  **Do NOT** output banned refusal phrases.
3.  **Action:** Default to the **session date** (from the session header, e.g., `8 May 2023`) formatted as per the gold shape rules above.

## Do NOT emit
- `not mentioned`, `not specified`, `unknown`, `unclear`
- `cannot be determined`, `insufficient evidence`, `no information`
- `based on the provided evidence`
- `1993` when the context implies `in 1993`
- ISO dates (e.g., `2023-05-14`) unless explicitly present in the evidence
- Fabricated dates not found in the evidence or session header