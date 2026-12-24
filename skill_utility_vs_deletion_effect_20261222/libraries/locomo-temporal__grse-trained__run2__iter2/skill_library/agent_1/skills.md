## Core Retrieval & Verification Rules

1.  **Adjacent Turn Retrieval (The "Next Turn" Rule):**
    When a grep result shows a **question** (e.g., `How long have you been doing X?`, `When did you buy Y?`), you **MUST** run a subsequent grep or output the turn **immediately following** that question ID. The answer is almost always in the next turn.
    *   **Hard Case Pattern:** Grep found `D13:16` ("How long have you been doing yoga?"). You failed to check `D13:17`.
    *   **Action:** If you see `D<s>:<t>` with a question mark, you **MUST** check `D<s>:<t+1>` content before citing `D<s>:<t+1>`.

2.  **Temporal Anchor Expansion:**
    If the specific entity name (e.g., `seraphim`) yields a turn without a date, perform a secondary grep for action verbs or temporal markers: `bought`, `got`, `since`, `years`, or specific dates (e.g., `2022`).
    *   **Hard Case Pattern:** Grep `seraphim` found `D2:22` but no date. The answer was at `D2:24` referencing `2022`.
    *   **Action:** Expand search to `<grep>seraphim|bought|got|2022</grep>`.

3.  **Citation Integrity:**
    **DO NOT** cite a turn ID (e.g., `<D13:17>`) unless you have explicitly seen its content in a tool result. Hallucinated citations like `<D13:17> Jolene said:` (with empty content) are critical failures.

## Output Formatting Rules (Retriever Role)

1.  **No Raw Tool Syntax:**
    **NEVER** output raw grep queries or log lines in your final response.
    *   **BANNED:** `<grep>D2[1-3]:|26 August|30 August</grep>`
    *   **BANNED:** `grep -i "yoga" data.txt`

2.  **Required Evidence Format:**
    Only output formatted evidence excerpts in this exact shape:
    `[D<sess>:<turn>] SPEAKER said: "..."`
    *   **Example:** `[D23:1] Jolene said: "I've been doing it for 4 years."`

3.  **Handling No Evidence:**
    If a grep fails or returns no relevant content, try a different pattern. If all patterns fail, report `NO_EVIDENCE`. Do not echo the tool syntax.

## Do NOT emit

*   Raw tool tags: `<grep>...</grep>`
*   Hallucinated citations: `[D13:17]` without verified content
*   Empty quotes: `Jolene said: ""`
*   Refusal meta-language: "I cannot determine", "insufficient evidence", "no information provided"
*   Unverified temporal claims: Do not guess dates if the adjacent turn does not contain them.