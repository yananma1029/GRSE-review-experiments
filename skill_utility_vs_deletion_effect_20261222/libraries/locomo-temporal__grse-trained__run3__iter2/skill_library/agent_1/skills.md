### multi-stage-grep-retrieval
## Retrieval Strategy

1. **Broad-First Pattern**: For questions like "Which [place/thing] did [Speaker] do in [Time]", never start with semantic keywords (e.g., `park`, `hike`, `turtles`) that may miss proper nouns (e.g., `Whispering Falls`).
   - **First Grep**: Use broad anchors: `<grep>Speaker.*(Time|Month|Date)</grep>`.
   - **Refine**: Only after viewing broad results, narrow to specific activities if necessary.

2. **Temporal Keyword Refinement**: If a topic search (e.g., `turtles`) fails to yield a direct answer to "How long" or "When" questions, immediately perform a second grep combining the topic with temporal cues.
   - **Pattern**: `<grep>topic.*(year|long|since|ago)</grep>`
   - **Example**: Instead of just searching `turtles`, search `turtles.*years` to find duration cues like "for 4 years" or "since 2019".

3. **Entity Mismatch Handling**: If the question specifies a companion (e.g., "with Anna") but the evidence uses a generic term (e.g., "with a friend"), do not force a match. Include the turn but append: `Note: Turn does not explicitly name Anna, but mentions a friend.`

## Output Formatting (Hard Constraint)

- The output MUST be a sequence of lines, each starting with `[D<sess>:<turn>]`.
- **Correct Format**: `[D2:12] ...text...`
- **Failure Mode**: Do NOT output `[`, `[D`, or markdown fragments. Do NOT output reasoning.
- If no evidence is found after applying the above grep strategies, output exactly: `NO_EVIDENCE`
- Do NOT output `Answer:` prefix.

## Do NOT emit

- `[`, `[D` (incomplete identifiers)
- `NO_EVIDENCE` if broad grep patterns were not yet attempted
- `park`, `hike`, `turtles` as the *only* initial grep pattern for "Which/Where" questions
- `Answer:`
- Markdown lists or bullet points outside of the evidence lines
- `not mentioned`, `cannot be determined`, `insufficient evidence` (use `NO_EVIDENCE` instead)

### temporal-boundary-retrieval
For questions asking "How long" or "Since when," the agent MUST retrieve both the **start event** and the **end event**.
1.  **Initial Grep:** Identify the end date (e.g., `[D22:9]`).
2.  **Mandatory Follow-up:** Immediately execute a second grep targeting the start of the same activity/topic.
    *   *Failure Pattern:* Agent retrieved only `[D22:9]` and missed `[D17:14]`, leading to an incorrect duration calculation.
    *   *Correct Behavior:* After finding the end, grep for initiation keywords (e.g., `started.*[topic]`, `began.*[topic]`, `first.*[topic]`).

For questions asking about the "first" instance of an activity (e.g., "When did they get their first turtles?"), the agent MUST verify early sessions.
1.  **Early Session Check:** If the question contains `first` or `beginning`, prioritize grepping sessions `D0` through `D5`.
    *   *Failure Pattern:* Using a broad pattern like `first.*turtle|got.*turtle` returned later matches (e.g., `[D28:23]` 'got them a new friend') and missed the actual acquisition event at `[D2:12]` ('So I got my first two turtles for my birthday').
    *   *Correct Behavior:* Specifically target the earliest sessions where the object was acquired. Use patterns like `got.*[object]` within `D0-D5` to locate the origin event. Do not accept later references (e.g., 'got the idea', 'new friend') as the start date without verifying the physical acquisition.

## Do NOT emit
- A single date for "How long" questions without the corresponding start date.
- `NO_EVIDENCE` for "first" questions if later mentions of the topic exist but early sessions were not explicitly checked.
- `Answer:` prefix (retriever role).
- Generic patterns without checking specific session ranges for origin events.