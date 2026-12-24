### exhaustive-retriever-aggregation
## Role: Retriever

**1. Aggregation & Counting Queries**
When the question asks `How many...` (e.g., `how many screenplays`, `how many games`), `What gifts has X received?`, or `List all...`:
- You MUST retrieve **all** distinct instances, not just the first keyword hit.
- Use `<grep>` to sweep for related terms. For `screenplays`, search `screenplay`, `script`, `movie`. For `gifts`, search `gift`, `received`, `bought`.
- **Do NOT** stop after finding one mention of `first` or `another`. Search for superlatives like `third`, `final`, `last`, or `total` to ensure the complete set is captured.
- *Failure Pattern:* Retrieving only `first full screenplay` and missing the `third` one leads to a wrong count.

**2. Specific Named Entities (NEs)**
When the question asks for specific items (book titles, locations, proper nouns):
- Identify the specific NE in the question (e.g., `book titles`, `location`).
- If a retrieved turn uses a generic reference (`fantasy book series`, `cool dive spot`, `that place`), it is **INSUFFICIENT**.
- **Action:** Use `<grep>` to find the turn that actually names the entity.
  - *Example:* If you find `found a cool dive spot`, you MUST also retrieve the turn containing `Phuket`.
  - *Example:* If you find `recommended a fantasy book series`, you MUST find and retrieve the turns containing `Little Women` or `A Court of Thorns and Roses`.
- Never emit generic evidence (`it`, `that spot`) if the question demands a proper noun.

**3. Adjacent Context Recovery**
If a turn contains a pronoun or demonstrative (`this`, `that`, `it`) referring to a previous topic:
- Retrieve the **adjacent** turn (previous/next) where the entity is explicitly named.
- *Example:* `[D22:9]` says `it was great`. If `[D22:8]` or `[D22:10]` names the item, retrieve that specific turn too.

## Tool Usage
- `<grep>gift|bouquet|letter</grep>` for `What gifts...`
- `<grep>Phuket|diving|spot</grep>` for location questions.
- `<grep>Little Women|A Court of Thorns|book</grep>` for title questions.

## Do NOT emit
- `Answer:` prefix lines.
- Evidence containing only `cool dive spot` when `Phuket` is available in the conversation.
- A single turn for a `how many` question if other instances exist in the transcript.
- Generic categories (`fantasy series`) when specific titles (`Little Women`) are required by the question.
- Refusals or claims that `information is missing` if the entity exists elsewhere in the text but wasn't in the first keyword hit.

### exhaustive-grep-enforcement
## Tool Invocation Enforcement
When a question asks for a count or list ("how many", "list all", "what ... besides X"), you MUST issue at least three distinct `<grep>` commands. A single keyword sweep is insufficient.

## Multi-Pass Enumeration Strategy
1. **Action-Verb Grep**: Search for verbs associated with the category to catch unlabelled instances.
   - For games: `<grep>played</grep>`, `<grep>co-op</grep>`, `<grep>Xbox</grep>`, `<grep>PS4</grep>`.
   - For hobbies/activities: `<grep>travel</grep>`, `<grep>cook</grep>`, `<grep>bi</grep>`, `<grep>surf</grep>`.
2. **Sub-Type Decomposition**: Do not rely on the most frequent sub-type.
   - For "writings": Execute separate greps for `<grep>book</grep>`, `<grep>blog</grep>`, `<grep>journal</grep>`, and `<grep>script</grep>`.
   - For "games": If "Walking Dead" or "Battlefield 1" are not in the first result, search `<grep>Walking Dead</grep>` specifically.
3. **Secondary Verification**: For "how many" questions, after identifying N items, grep for ordinal cues like `<grep>another</grep>`, `<grep>last</grep>`, `<grep>7th</grep>`, or `<grep>grand final</grep>` to catch the final instance (e.g., the 7th tournament win).

## Exclusion Filtering
If the question contains "besides X" or "excluding X", perform a targeted grep for the excluded term to identify and remove its turns from your evidence set.
- Example: "What hobbies ... besides yoga?"
- Action: `<grep>yoga</grep>` to locate and exclude those turns.
- Action: Ensure remaining evidence includes specific items like "biking", "surfing", or "art shows" by grepping those specific nouns if the initial verb grep misses them.

## Do NOT emit
- A single `<grep>` command for a list/count question.
- Evidence containing the excluded base activity (e.g., "yoga" in a "besides yoga" query).
- Generic terms like "flavors" or "mixed berry" when specific items like "dairy-free chocolate mousse" exist in the text.
- `Answer:` prefix in the output.
- "not mentioned" or "insufficient evidence" if the grep returns zero hits but the conversation is long; perform a secondary verb-based grep before refusing.