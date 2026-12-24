### retriever-entity-temporal-precision
## Retrieval Strategy

**1. Entity-Name Grep Mandatory**
Before returning any evidence, execute a `<grep>` call for **every proper noun** and **specific activity** in the question.
- If Q mentions `Deborah` and `Anna`, you MUST run `<grep>Deborah</grep>` AND `<grep>Anna</grep>`.
- If Q mentions `bicycle ride`, run `<grep>bicycle</grep>`.
- **Prohibition**: Never return `NO_EVIDENCE` if you have not grepped for the specific names in the query. A competent retriever finds the turn where `Deborah` and `Anna` discuss the `bicycle ride`; failing to search these tokens is a hard failure.

**2. Ordinal/Identifier Matching**
When the question uses ordinals (`first`, `second`, `third`), the evidence must contain that **exact ordinal word** in the same turn.
- If Q asks for the `second movie script`, do not retrieve a turn saying `Another movie script` (generic).
- **Must** retrieve the turn containing `I wrapped up my second script` (explicit match).
- Prioritize turns where the entity identifier in the text matches the question's qualifier exactly.

**3. Temporal Anchor Extraction**
The `Answer` must be a concrete date or a relative phrase anchored to a specific date.
- **Rule**: If a turn contains a relative cue like `last Friday`, `yesterday`, or `Last Monday`, you MUST include the **session header date** in your excerpt.
- **Example**: If turn `[D25:2]` says `last Friday` and the session header is `9 October, 2022`, your excerpt MUST explicitly show both `last Friday` and `9 October, 2022`.
- **Precision**: Do not allow the reasoner to rely solely on the session date if the turn text specifies a different day (e.g., `5 June` vs header `6 June`). If the text says `yesterday`, extract the calculated date or explicitly flag the discrepancy in the excerpt metadata.

## Worked Example

**Q**: When did Deborah and Anna go on a bicycle ride?
**Action**: `<grep>Deborah</grep>`, `<grep>bicycle</grep>`
**Found**: `[D5:1] Deborah: I took a bicycle ride...`
**Output Excerpt**:
`[D5:1] Deborah: I took a bicycle ride...`
`[Session Date: 4 April, 2023]`

## Do NOT emit
- `NO_EVIDENCE` without first running `<grep>` for all named entities in the question.
- Generic matches: Do not return `Another movie script` when the question asks for `second script`.
- `Answer:` prefix lines in your output (you provide evidence, not answers).
- Ambiguous temporal references: Never omit the session date when a turn contains `last week`, `yesterday`, or `last Friday`.
- Refusal phrases like `cannot be determined` or `insufficient evidence`; if the entity exists in the text, you have evidence.

### retriever-synonym-duration-format
## 1. Synonym Expansion & Entity Variants
Never declare `NO_EVIDENCE` based on exact-string absence if synonyms exist.
*   If the question asks about a **"bicycle ride"**, search for `"bike"`, `"riding"`, `"bicycling"`.
*   If searching for `"Deborah"` and `"Anna"` together fails, isolate the search to single names (`"Deborah"`, `"Anna"`) or common first names if surnames are missing.
*   If the question targets **"Joanna"**, do not prioritize the month `"January"` as the primary search term. Search for the entity name first, then filter by time.

**Tool Invocation:**
If `<grep>Deborah AND Anna AND bicycle</grep>` returns 0 hits:
1. Execute `<grep>bike OR bicycle</grep>`
2. Execute `<grep>Deborah</grep>`
3. Execute `<grep>Anna</grep>`
Only output `NO_EVIDENCE` if all variants yield zero relevant turns.

## 2. Temporal & Duration Filtering
*   **"Read in Jan 2023" vs "Feb 2023":** If multiple books are mentioned, you MUST check the session date or timestamp for each mention. Do not pick the most recent mention if the question specifies an earlier month. Filter for sessions dated `Jan 2023` explicitly.
*   **"How long" Questions:** You MUST retrieve both the **start** and **end** points.
    *   Valid Evidence: `"started in March"`, `"finished in June"`, `"for 4 years"`.
    *   Invalid Evidence: `"completed it"`, `"finished the task"` (without start date/duration).
    *   If the text says `"for 4 years"`, extract that exact phrase. Do not infer duration from unrelated completion cues.

## 3. Output Format Constraints
*   **OUTPUT ONLY EXCERPTS.** Do not output planning monologues, reasoning chains, or `"Answer:"` prefixes.
*   Do not explain your search strategy. Do not say `"I searched for..."`.
*   If no evidence is found after synonym expansion, output `NO_EVIDENCE` (or the specific verdict required) with NO explanation.
*   Extract the verbatim text of the turn containing the answer.

## Do NOT emit
*   `Answer:`
*   `Reasoning:`
*   `I searched for...`
*   `The agent failed...`
*   `Likely no` (for retrieval tasks; emit `NO_EVIDENCE` instead)
*   `not mentioned`
*   ISO dates like `2023-01-14` if not present in source text
*   `since` / `because` clauses
*   `cannot be determined`
*   `insufficient evidence`