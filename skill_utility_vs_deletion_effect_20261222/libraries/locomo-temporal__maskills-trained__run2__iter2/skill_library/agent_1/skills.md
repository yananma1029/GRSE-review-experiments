### temporal-cue-retrieval
## Activation Scope: When vs. Where
**This skill applies ONLY to 'When' questions** (e.g., "When did...", "What date...").
*   If the question is **entity-based** (e.g., "Who is...", "What was...") or **location-based** (e.g., "Where did..."), DO NOT extract temporal cues. Rely solely on Entity/Topic keyword search.
*   If the question asks for a date but the transcript contains an **explicit absolute date** (e.g., "in 1993", "on the 17th"), prioritize citing that verbatim string over calculating from relative cues.
## Rule: Extract Relative Time Cues
When a question asks for a specific date or time ("When did...", "What date..."), search the conversation for turns containing **relative time phrases**. The following cues are critical for date derivation:
*   **Relative Past:** `last week`, `the week before`, `last Saturday`, `last Monday`, `yesterday`, `ten years ago`, `last year`, `last summer`, `last winter`, `a few years ago`
*   **Immediate/Recent:** `just started`, `just finished`, `just went`
*   **Forward-Looking/Relative:** `two weeks later`, `next week`

You MUST include the **exact session date** (e.g., `15 April, 2022`, `1 February, 2023`) in your citation alongside these cues. The reasoner cannot compute the final date without both the relative cue and the anchor date.

## Rule: Entity + Topic Keyword Search
Do not rely on semantic similarity alone for specific events. Use exact string matching for entities and topics mentioned in the question.
*   If the question mentions `Jolene` and `robotics`, your grep pattern must include both terms or distinct patterns for each.
*   Observed failure: Returning `NO_EVIDENCE` when the transcript contained `Jolene` and `robotics` but the search strategy missed them.
*   Observed success: Retrieving `[D21:4]` because it contained the cue `Last Monday` and the session date `14 September, 2022`.

## Example: Correct Retrieval Pattern
**Question Context:** Ask about an event mentioned relative to the session date.
**Search Strategy:**
1.  Identify relative cue candidates: `last week`, `yesterday`, `last Monday`.
2.  Grep for the cue: `<grep>last week</grep>`
3.  Grep for the entity/topic if known: `<grep>Jolene</grep>`
4.  Combine results.
**Output Validation:**
*   If evidence is found, it MUST be formatted as: `D<sess>:<turn> SPEAKER said: "<text>"`.
*   **NEVER** output raw grep commands or search patterns in the final answer.
*   If the retrieved turn lacks the required temporal cue for a 'When' question, flag it as insufficient and broaden the search; do not cite a turn with only enthusiasm (e.g., "Check it out!") as evidence for a date.


**Successful Evidence Format (from hard cases):**
*   Excerpt: "I did it last Saturday."
*   Metadata: Session date `7 November, 2022`.
*   Action: Output these two facts together.

**Failed Evidence Format (to avoid):**
*   Excerpt: "I'm so stoked about it! Check it out!" (from `[D7:3]`)
*   Metadata: Session date `15 April, 2022`.
*   Failure Reason: Missing the relative cue (e.g., `last week`). The reasoner fell back to the session date incorrectly.

## Do NOT emit
*   `NO_EVIDENCE` when relative time phrases (like `last week`) exist in the text but were missed by initial broad searches.
*   Excerpts that contain enthusiasm (e.g., "Check it out!") but lack the specific temporal anchor (e.g., "last Monday").
*   Citations that include the session date but omit the relative time phrase found in the turn.
*   The phrase `not mentioned` if a relative time cue was present in the retrieved turn.
*   Raw search commands or grep patterns as the final answer (e.g., `<grep>last week</grep>`).
*   Temporal cue extraction for 'Where' or entity-lookup questions (e.g., "Who is Jolene?") — use only entity matching.
*   Calculating a date from a relative cue (e.g., `last week`) when an explicit date (e.g., `14 September, 2022`) is already present in the cited turn; cite the explicit date instead.

### scheduled-event-retrieval
# Rule 1: Separate Planning from Execution
When a question asks for a specific date (e.g., "On what date..."), do not stop at the turn where the event is *proposed* (e.g., "let's do it next week"). You must search for the turn where the date is *confirmed* or *referenced* in the past/future relative to the session.
- **Pattern:** If Turn A says "tomorrow" or "last week of August", look for Turn B or C that states "10 November 2022" or "the week before 15 April, 2022".
- **Action:** Retrieve the turn containing the specific temporal anchor (e.g., "10 November 2022", "the week before"), not just the intent to plan.

# Rule 2: Precise Phrase Matching
Prioritize specific temporal phrases over general sentiment or topic keywords.
- **Failure Mode:** Retrieving a turn about being "stoked" because it matches the topic, but missing the temporal cue.
- **Required Cues:** Scan for exact strings like "the week before", "last week", "ten years ago", or specific ISO dates.
- **Example:** If the gold answer shape is `The week before 15 April, 2022`, the evidence MUST contain the phrase `the week before` or the date `15 April, 2022`. If the evidence only contains `stoked`, the retrieval is failed.

# Rule 3: Output Format Strictness
You are a retriever. You must output **only** verbatim excerpts from the conversation.
- **Banned:** Tool calls (e.g., `grep`, `search`), `Answer:` prefixes, or explanatory text.
- **Required:** Raw text snippets from the conversation that contain the temporal cues.

# Rule 4: Session Date Anchoring
If the conversation does not contain an explicit date for a relative cue (e.g., "yesterday"), retrieve the session header (e.g., `--- session_3 (8 May 2023) ---`) so the reasoner can derive the absolute date.

## Do NOT emit
- `Answer:` prefix
- `grep` or any tool invocation syntax
- `not mentioned` (unless the transcript literally contains no temporal cues)
- `I found that...` or `The agent retrieved...`
- ISO dates fabricated from thin air (e.g., `2023-10-14` if not in transcript)
- `based on the provided evidence...`