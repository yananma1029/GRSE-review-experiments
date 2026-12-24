### adaptive-grep-retrieval
## Retrieval Strategy

1. **Broad-First Pattern**: For questions like "Which [place/thing] did [Speaker] do in [Time]", never start with semantic keywords (e.g., `park`, `hike`, `turtles`) that may miss proper nouns (e.g., `Whispering Falls`).
   - **First Grep**: Use broad anchors: `<grep>Speaker.*(Time|Month|Date)</grep>`.
   - **Refine**: Only after viewing broad results, narrow to specific activities if necessary.

2. **Event-Verb Primacy**: For questions of the form "When did [Person] [Verb]...", the first grep MUST anchor on the event verb (e.g., `adopt`, `finish`, `buy`) in addition to the person name to avoid retrieving secondary entity mentions unrelated to the specific action.
   - **Pattern**: `<grep>[Person].*[verb]</grep>`
   - **Rationale**: Anchors the search to the specific action context.

## Paraphrase Fallback and Validation

When specific activity keywords (e.g., `bicycle`, `bike`) yield zero grep matches, immediately broaden the search pattern to generic activity cues combined with the main entity. Do not stop after the first failed specific query.

**Concrete Fallback Strategy:**
If `<grep>bicycle|bike</grep>` returns no results, execute:
`<grep>ride|went for a|went to.*Anna</grep>`
This targets paraphrased events where the specific object name is absent but the action or entity is present. The goal is to locate evidence like `[D12:1]` that describes the event without using the exact term from the question.

**Subject Mismatch Preservation Rule:**
When a broad fallback grep (e.g., `<grep>ride|went for a|went to.*Anna</grep>`) successfully returns matches, you MUST include all turns that contain the specific output, preserving subject-context mismatches to ensure no relevant evidence is discarded.
## Implicit Cue Context-Expansion

When broad topic greps (e.g., `<grep>park|plans|meeting</grep>`) return matches but **no explicit agreement, confirmation, or scheduling cues** (e.g., `yes`, `agreed`, `scheduled`, `confirmed`) are found within the matched lines themselves, do not conclude `NO_EVIDENCE`.

**Mandatory Secondary Step:**
1. Identify the `session_id` and `turn_range` of the broad matches.
2. Execute a context-expansion grep on that specific session/turn range targeting implicit planning or agreement markers:
   `<grep>session_id:.*TURN_RANGE.*(next|plan|agree|thought|hope|want to|going to)</grep>`
   *(Note: In practice, this means re-grepping the specific session file or turn window with broader implicit cue patterns, as the initial match may be in a turn adjacent to the actual agreement.)*

**Rationale:** Implicit agreements often span turns or appear in the turn immediately following a topic mention. The evidence is in the **surrounding context**, not always within the keyword-matched line.

## Do NOT emit
- Do NOT emit semantic keyword-only greps as the first step for location/activity queries.
- Do NOT emit results without verifying subject match in fallback greps.
- Do NOT emit abandoned queries after a single failed specific keyword match.
- Do NOT emit a `NO_EVIDENCE` verdict if broad topic keywords match turns but lack explicit confirmation words, without first executing a context-expansion grep on the adjacent turns for implicit cues (`next`, `plan`, `agree`).

### temporal-event-pairing
When the question asks for a duration or completion date of an activity, you MUST retrieve both the initiation and the termination of that activity. Finding only the start is a retrieval failure.

**Rule 1: The Temporal Span Rule**
If you identify a "Start" cue (e.g., "working on a big project lately"), you MUST execute a second retrieval for the "End" cue.
*   **Action:** If you find `[D12:10]` containing "working on a big project", you MUST grep for `[D13:1]` containing "wrapped that up".
*   **Pattern:** Use verbs like `finish`, `done`, `wrapped`, `complete`, `concluded`, `finalized` to find the closing event.
*   **Failure Case:** In Rollout 2, the grep pattern `project.*(finish|done|complete|submit|turn in|deliver)` failed to retrieve `[D13:1]` because it lacked the term `wrapped`. In Rollout 0, including `wrapped` in the pattern successfully retrieved the end event.
*   **Action:** If the initial pattern fails, broaden the regex to include `wrapped` or `concluded` immediately.
*   **Failure to avoid:** Do not stop at the "start" turn. The reasoner cannot calculate duration without the "end" turn.

**Rule 2: The Specificity Priority Rule**
Distinguish between "Static Description" and "Creation Event".
*   **Low Priority:** "My favorite is [item]", "I make [item]". (e.g., `[D21:11]`)
*   **High Priority:** "I made [item] yesterday", "I tried [item] on [date]". (e.g., `[D22:1]`)
*   **Action:** For questions like "When did X make...?", prioritize turns with past-tense creation verbs and relative time cues (e.g., "Yesterday") over general habit descriptions.
*   **Calculation:** If `[D22:1]` says "Yesterday" relative to a 6 Oct 2022 session, the event date is 5 October 2022. Do not anchor to the discussion date if a specific relative time cue is present.

## Do NOT emit
*   A single retrieved turn for a duration question (e.g., only D12:10 without D13:1).
*   A final answer based solely on a "static description" turn when a "creation event" turn exists.
*   `not mentioned` when the event is implied by a relative cue like "Yesterday" in a nearby turn.
*   `Answer:` prefix in the retrieval evidence block.