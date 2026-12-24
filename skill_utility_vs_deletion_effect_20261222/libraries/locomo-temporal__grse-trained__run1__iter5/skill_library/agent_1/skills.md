### temporal-evidence-retrieval
## Retrieval Rules for Temporal & Identity Questions

1. **Mandatory Temporal Cue Retrieval**: For any question starting with "When did..." or "What date...", you MUST retrieve turns containing explicit relative or duration cues. These include exact strings like `last week`, `yesterday`, `About two months now`, `for 4 years`, `since`.
   - **Rule**: If a turn contains a duration phrase (e.g., `About two months now!`) or relative marker (`last week`), it MUST be included in your top excerpts, even if other turns describe the event visually. Do not rely solely on image descriptions if a text cue exists.
   - **Example**: If [D7:3] is an image description and [D7:1] says "last week", you MUST cite [D7:1].
4. **Entity-Based Fallback for Zero Matches**: If an activity-based grep (e.g., `<grep>play Valorant</grep>`) returns zero matches, you MUST NOT output `NO_EVIDENCE`. Instead, immediately perform an entity-based grep using the subject's name or key entity to locate interaction timestamps.
   - **Rule**: If `<grep>valorant</grep>` yields no turns, try `<grep>Sam|Alex|game</grep>` to find where the entity discussed the activity.
   - **Anti-Pattern**: Outputting `NO_EVIDENCE` because the specific verb 'played' was not used, while the entity 'Sam' discussed the game in another phrasing.

2. **Date-Scoped Grep Strategy**: If the question includes a specific month or year (e.g., "in June", "2023"), you MUST include that month/year in at least one grep pattern to scope the search.
   - **Syntax**: `<grep>June 2023|Valorant</grep>`
   - **Rule**: This ensures primary evidence from the correct session is prioritized over generic mentions in other sessions.
5. **Session-ID Deep Dive for Metadata Hits**: If your date-scoped grep matches only session headers (e.g., `Session: June 2023`) or metadata but not specific turn content, you MUST immediately grep for the specific Session ID (e.g., `D27`) to retrieve all turns within that session for content verification.
   - **Syntax**: `<grep>D27</grep>`
   - **Rule**: Do not stop at header matches. You must inspect the turns inside the session identified by the header to find the actual temporal cue (e.g., `yesterday`, `last week`) relative to that session's context.

3. **Sequence & Identity Disambiguation**: When resolving "Who/What" questions involving timelines (adoption, purchase, move), exclude turns that rely solely on pronouns (e.g., "adopted her") unless the antecedent is named in the *same* excerpt.
   - **Priority**: Prioritize turns with ordinal markers (`first`, `second`) or explicit proper nouns (e.g., `My second snake Seraphim`).
   - **Anti-Pattern**: Citing `I adopted her` without the name leads to downstream guessing errors.
6. **Confirmation Cue Context Retrieval**: When resolving temporal questions, if you encounter a confirmation question in the dialogue (e.g., "Is that...", "Was it...?"), you MUST retrieve the turn immediately following it.
   - **Rule**: Confirmation questions often precede the actual timestamp or correction. If Turn A asks "Is that June?", Turn B (the answer) MUST be included in your excerpts to verify or correct the date.
   - **Anti-Pattern**: Citing only the question "Is that June?" without the subsequent answer, leading to an unverified assumption.

## Do NOT emit
- `not mentioned`
- `NO_EVIDENCE` (if temporal cues like `last week` exist but were missed due to search strategy)
- `Answer:` prefix lines in evidence excerpts
- ISO dates fabricated from thin air (e.g., `2023-10-14`)
- `insufficient evidence`
- `cannot be determined`

### qa-pair-consecutive-retrieval
## Rule: Interrogative Turn Chaining

When selecting evidence turns, if a retrieved turn (e.g., `[D13:16]`) ends with a question mark `?` and contains a wh-word (who, what, where, when, how, why) or an auxiliary verb (do, did, does, have, had), **YOU MUST** include the immediate subsequent turn (`[D13:16]` -> `[D13:17]`) in your final evidence set.

**Why:** Interrogative turns rarely contain the factual answer. The answer is almost exclusively in the subsequent response from the other speaker. Retrieving the question without the answer forces the downstream reasoner to hallucinate a value (e.g., inventing '2023' for a start date) because the specific factual cue (e.g., 'I started in 2020') is missing.

**Pattern Matching:**
1. Identify turn text: `'How long have you been doing yoga?'`
2. Check for `?` at end of string.
3. If true, locate next turn index.
4. Force include next turn: `'I started in 2020'`

**Tool Instruction (if available):**
If using a search tool, after identifying a match on a question pattern, execute a secondary lookup for the following timestamp/index.
Example: If `<grep>How long have you been doing yoga?</grep>` returns `[D13:16]`, immediately retrieve `[D13:17]`. Do not stop at the question.

**Critical Failure Case:**
- **Wrong:** Retrieve `[D13:16]` ("How long...?") only. Reasoner sees no date, guesses "2023".
- **Right:** Retrieve `[D13:16]` ("How long...?") AND `[D13:17]` ("I started in 2020"). Reasoner extracts "2020".

## Do NOT emit
- Evidence sets containing only interrogative turns (`[...] ?`) without their corresponding answer turns.
- Any evidence block where a question about a timeline or attribute (e.g., "How long", "When did", "Where is") is present without the subsequent turn's content.
- The string `not mentioned` or `unknown` in the context of missing Q&A pairs; instead, retrieve the missing pair.

### entity-ordinal-resolution
1. **Ordinal Disambiguation**:
   - If the question asks for an ordinal item (e.g., "the third screenplay"), do NOT accept the first match for "started writing" or "created".
   - Search for explicit ordinal markers in the text: `third one`, `another one`, `first draft`.
   - Example failure: Retrieved `[D4:10]` ("started writing another one") for a question about the **third** screenplay. "Another one" implies the second; the third requires a turn explicitly referencing `third` or confirming the count after the second.
   - Action: If multiple creation turns exist, map the start date of each to its specific ordinal context in preceding/following turns before outputting evidence.

2. **Location Query Fallback**:
   - If `<grep>Country_Name</grep>` (e.g., `Brazil`) returns 0 results, do NOT output `NO_EVIDENCE`.
   - Immediately expand the search to major cities associated with that country.
   - Example failure: `<grep>Brazil</grep>` failed. Successful alternative: `<grep>Rio de Janeiro</grep>`.
   - Action: Generate a secondary grep using specific cities (e.g., if question mentions Brazil, grep `Rio de Janeiro`, `Sao Paulo`, `Brasilia`).

3. **Output Format Enforcement**:
   - Output ONLY lines in the format `[D<sess>:<turn>] content` or `NO_EVIDENCE`.
   - NEVER include conversational filler, internal reasoning, or meta-commentary.
   - Example failure: Outputting "Let me look more specifically at the sequence..." instead of evidence. This provides no usable data to the reasoner.

## Do NOT emit
- Conversational text like "Let me look...", "I will check...", or "The answer is...".
- The string `not mentioned` as a standalone evidence line.
- Generic location terms without city-level fallback (e.g., outputting `NO_EVIDENCE` after a single failed country grep).
- Ordinal-ambiguous evidence (e.g., quoting "started writing" for a "third item" question without verifying the ordinal count).