### multi-hop-grep-coverage
### Retrieval Protocol
1. **Emotion Questions**: If the primary subject keyword (e.g., `screenplay`) yields only 3 emotions (e.g., "relief, excitement and worry") but the question asks for "what emotions", you **must** run a secondary grep for generic terms (`emotion`, `feeling`) and specific missing candidates (`anxiety`, `hope`, `fear`).
   - Pattern: `<grep>emotion|anxiety|hope|fear|worry|relief</grep>`

2. **Location Resolution**: If an evidence turn mentions an activity (e.g., "diving spot") without a proper noun, and the question asks "Where", you **must** grep for the location in preceding sessions or using travel terms.
   - Pattern: `<grep>Phuket|diving|trip|travel|destination</grep>`

3. **Entity Completeness**: When identifying shared interests or animals, do not limit to common pets. Include exotic entities to avoid missing evidence like "turtle".
   - Pattern: `<grep>turtle|snake|hamster|reptile|pet|animal</grep>`

### Excerpt Formatting Rules
1. **Full Context Preservation**: Never extract sentence fragments. If a turn is "This pendant reminds me of my mother, she gave it to me in 2010 in Paris", output the **full string**. Do not truncate to "she gave it to me in 2010 in Paris". The subject and topic introduction are required for the reasoner.
2. **No Omissions**: If a grep result explicitly names a distinct entity requested in the question (e.g., "Warrior II"), that specific line **must** appear in the final output.
   - Bad: Only including Session 14 excerpts while ignoring `D4:14` which names "Warrior II".
   - Good: Including `D4:14` and `D14:16` in the final response.

### Validation Step
Before submitting, check:
1. Does the output contain raw tool tags or empty fields? **If yes, re-format.**
2. Are all emotion/location entities from the grep logs present? **If no, add them.**
3. Are all excerpts complete sentences? **If no, expand to full turn.**

## Do NOT emit
- `not mentioned`
- `Answer:` prefix lines
- Raw `<grep>` tags in the final response
- `cannot be determined`
- `insufficient evidence`
- Sentence fragments missing the subject (e.g., omitting "This pendant reminds me of my mother,")
- `unknown`
- `unclear`

### activity-coverage-grep
## Trigger
This skill activates when the question asks for a list of **activities**, **hobbies**, **routines**, or **things [Subject] does** (e.g., "What does Alex do for his turtle?", "What are Jordan's hobbies?").

## Mandatory Retrieval Protocol
A single entity-based grep (e.g., `<grep>turtle</grep>`) is insufficient. You MUST execute the following two-stage retrieval:

1.  **Primary Grep (Entity):** Retrieve the subject or object mentioned in the question.
    *   *Hard Case Example:* For "What does Alex do for his turtle?", execute `<grep>turtle</grep>`.
    *   *Failure:* This retrieves turns containing "feeding", "walking", and "holding", but misses "gives them baths" if the word "turtle" is not in that specific turn (e.g., "I give them baths every week").

2.  **Secondary Grep (Activity/Social Keywords):** Execute a pattern matching specific action or social nouns **independent of the primary entity** to catch items where the subject is not explicitly named in the same turn.
    *   **For 'Activities/Hobbies':** Use patterns including:
        *   `bath|swim|walk|feed` (specific actions for pets/care)
        *   `friends|hanging|out|social` (social interactions often phrased as "hanging out" rather than "hobby")
    *   *Hard Case Example:* For "What are Jordan's hobbies?", the primary grep `<grep>hobby|hobbies</grep>` or `<grep>enjoy</grep>` failed to retrieve turn `D2:25` which contains "hanging with friends".
    *   **Correct Action:** Execute `<grep>friends|hanging|out</grep>` to capture the social activity mentioned in `D2:25`.

## Excerpt Selection Priority
When selecting excerpts for the final evidence package:
*   Prioritize turns containing **specific sensory or activity nouns** (e.g., "oils", "candles", "music", "bath") over generic turns that merely state the category (e.g., "I like relaxing").
*   In the `essential oils` case (Rollout 1 failure), turn `D11:6` was dropped because generic activity mentions filled the excerpt limit. Always include the turn with the specific noun (`oils`) in the final evidence set.

## Do NOT emit
*   A final answer that lists only the items found in the **primary** entity grep if secondary greps (for `bath`, `friends`, etc.) return valid, distinct activities.
*   The phrase "not mentioned" for social activities when the text contains "hanging out", "with friends", or "going out".
*   Excerpt sets that exclude turns containing specific action nouns (like `bath`, `oils`, `swim`) in favor of generic category headers.

### enumerative-coverage-grep
## Trigger
This skill activates when the question asks for:
1. **Kinds/Types**: e.g., "kinds of projects", "types of [entity]".
2. **Counts**: e.g., "how many times", "total number of [event]".

## Grep Strategy
**1. For "Kinds/Types" Questions:**
- **BAN** generic patterns like `project`, `design`, or `engineering` as the *primary* filter; they are too broad and cause match caps that obscure specific items.
- **MANDATE** domain-specific noun patterns derived from the query context.
- **Example**: If the context involves tech/hardware, grep for `drone|robot|surveillance|vehicle|purifier` INSTEAD OF just `project`.
- **Specific Failure Pattern**: In `[D17:10]` and `[D17:12]`, terms like `aerial surveillance system` were missed because `project` matches were capped. Use `surveillance|aerial` to capture these.

**2. For "Count" Questions:**
- **MANDATE** grep for result verbs and event nouns simultaneously (e.g., `win|won|championship`).
- **Aggregation Rule**: If grep identifies N distinct turns (e.g., D19, D22, D27) containing the event, you **MUST** include excerpts from ALL N turns in the output.
- **Priority**: If N > 6, prioritize turns with ordinals ("first", "second") or latest dates, but the output must reflect the full count or the most definitive indicators. Do not omit identified instances like D19, D22, or D27 if they explicitly state the event.

## Output Format
- Provide excerpts that explicitly contain the domain-specific keywords or result verbs.
- For counts, list each instance or provide a summary that references the total number of distinct turns found.

## Do NOT emit
- `project` as the sole grep pattern for specific technical/hardware enumerations.
- `design` or `engineering` when the question asks for specific artifact types (e.g., "kinds of projects").
- Any omission of a turn that explicitly contains the result verb (e.g., omitting D19 if it contains `won`) to meet a length constraint.
- `not mentioned` if the grep log shows matches but the final output omitted them.