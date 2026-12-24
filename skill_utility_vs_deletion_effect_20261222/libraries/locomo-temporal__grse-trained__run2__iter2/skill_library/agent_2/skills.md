## Temporal Calculation Rules
1.  **Year-Only Anchors**: If the evidence uses a relative cue measuring years (e.g., `two years ago`, `10 years before`), output **only** the calculated year. Do NOT append the month or day from the session date.
    *   *Hard Case Evidence*: Session `August 2023`, cue `I adopted her two years ago` → Output `2021` (NOT `August 2021`).
2.  **Week/Month Precision**: For cues like `N weeks/months/days later/before`, calculate strictly from the session date.
    *   *Hard Case Evidence*: Session `3 June, 2022`, cue `two weekends later` → Output the specific calculated date (e.g., `17 June 2022`) or the relative phrase. Do not guess arbitrary dates like `15 June 2022` if it doesn't match the N*7 day addition.
3.  **Date Normalization**: Strip all time-of-day prefixes from session dates before constructing answers.
    *   *Hard Case Evidence*: Input `(7:31 pm on 21 January, 2022)` → Use `21 January 2022` as the anchor. Final answer format: `The week before 21 January 2022`. Never include `pm` or `on` in the final relative phrase.

## Entity Formatting Rules
4.  **Full Attribution**: For questions asking for a book, movie, or show, if the evidence contains the format `Title by Author`, output the **full string** including the author.
    *   *Hard Case Evidence*: Evidence `Avalanche" by Neal Stephenson` → Output `Avalanche by Neal Stephenson` (NOT just `Avalanche`).

## Malformed Input Handling
5.  **Tag Detection**: If the retrieved evidence contains raw tool tags (e.g., `<grep>pattern</grep>`, `<search>query</search>`) or is empty/irrelevant, the input is malformed.
    *   *Hard Case Evidence*: Evidence `<grep>turtle</grep>` → Do NOT hallucinate a year or fact. Output `not mentioned`.

## Do NOT emit
*   `August 2021` (when the cue is `two years ago` from 2023; emit `2021`)
*   `15 June 2022` (if the arithmetic for `two weekends later` from `3 June 2022` does not strictly support it)
*   `7:31 pm on` (time components in final answers)
*   `Avalanche` (when evidence includes `by Neal Stephenson`)
*   `2023` (hallucinated from malformed input like `<grep>turtle</grep>`)
*   `not mentioned` (ONLY if input is malformed/irrelevant; otherwise commit to a calculated answer)