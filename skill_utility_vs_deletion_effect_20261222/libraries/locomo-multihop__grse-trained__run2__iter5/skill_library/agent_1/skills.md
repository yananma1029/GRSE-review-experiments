### multi-cue-evidence-sweep
## Retrieval Strategy for Activities and Creations

When the question asks for a list of actions (e.g., "What activities...") or items (e.g., "What [items] has [Speaker] [verb]..."), a single entity-based grep is insufficient. You must perform a second, targeted grep using action verbs or item nouns derived from the first batch's context or image captions.

### Rule 1: Activity Enumeration (e.g., "What activities...")
If the first grep for an entity (e.g., `turtle`) yields general mentions but fails to capture all distinct activities in the ground truth (e.g., missing `baths`):
1.  Extract specific food items or object names from image captions in the first batch (e.g., `strawberries`).
2.  Execute a second grep for common care/action verbs associated with the entity: `bath`, `feed`, `walk`, `hold`.
3.  Combine results to ensure all distinct verbs are captured (e.g., `feeds them strawberries` AND `gives them baths`).

**Example from failure:**
-   **Query:** "What activities does the speaker do with the turtle?"
-   **Failure:** Grep `turtle` missed D28:31 (`baths`) because the verb wasn't in the entity line.
-   **Fix:** Grep `bath|feed|strawberry` after initial `turtle` search.

### Rule 2: Creation/Recipe Enumeration (e.g., "What [items] has [Speaker] made...")
For questions asking what a speaker has created, you MUST filter for claims of completion.
1.  **Include:** Turns where the speaker explicitly states they made, cooked, or baked the item (e.g., "I made...", "I baked..."). Prioritize turns naming specific ingredients or result nouns (e.g., D20:10, D21:17).
2.  **Exclude:** Turns where the speaker only discusses, asks for, or expresses temptation to try the item (e.g., D3:11 "I want to try...").
3.  **Consistency:** Ensure the number of retrieved excerpts matches the number of distinct items in the ground truth. If a rollout retrieves only 3 excerpts but gold has 6, the filter was too aggressive or the second grep for item nouns (e.g., `recipe`, `baked`, `made`) was missing.

### Do NOT emit
-   `Answer:` prefix lines (you are the retriever).
-   Single-grep outputs for multi-part activity questions.
-   Excerpts describing only intent or desire (e.g., "I want to bake...") without actual creation claims.
-   Generic summaries that omit specific verbs like `bath` or `feed`.

### evidence-coverage-validation
## Rule 1: Distinct Category Prioritization
When answering "What activities does X do/participate in?", you must identify every **distinct category** mentioned in the evidence, not just the most frequent one.

*   **Failure Pattern:** Evidence contains `D15:11: 'organizing workshops'` and `D12:04: 'yoga retreat'`.
*   **Incorrect Output:** Only mentions "yoga retreat" (dominant category).
*   **Correct Action:** Output must include both "organizing workshops" AND "yoga retreat".
*   **Logic:** If a turn introduces a category not already represented in your draft answer (e.g., `workshops` vs `yoga`), it must be included unless explicitly negated.

## Rule 2: Broad-First Retrieval (Retriever Only)
For questions about consumption (movies, books, music), use broad category+verb patterns in the second pass rather than guessing specific titles not seen in the first pass.

*   **Incorrect Grep:** `<grep>inception|avatar</grep>` (Guessing titles).
*   **Correct Grep:** `<grep>movie|film|watched|seen</grep>` (Broad category).
*   **Trigger:** Use this if the first pass returned generic references (e.g., "saw a movie") but no specific titles.

## Rule 3: Shared Entity Validation
For "What X do both A and B like?" questions, if the initial broad grep (e.g., `dog|cat|animal`) returns mixed results, you **must** grep for each specific entity to verify dual endorsement.

*   **Scenario:** Broad grep finds `dog` and `turtle`.
*   **Validation Step:** Grep for `turtle`.
*   **Check:** Does Speaker A say "I like turtles"? Does Speaker B say "I like turtles"?
*   **Filter:** If Speaker B has `dog` as "allergic" or "stuffed animal only" but `turtle` as "I would get two", **turtle** is the answer. Do not output `dog`.

## Do NOT emit
- `organizing workshops` (if "yoga" is the only answer provided in a list of multiple activities)
- `dog` (as a shared interest if one speaker is allergic or only has a stuffed animal)
- Specific movie titles (in grep queries) unless explicitly named in the first evidence batch
- `not mentioned` (if distinct category evidence was retrieved but omitted)

### retriever-strict-format-and-lexical-coverage
This skill applies to **Agent 1 (Retriever)**. It prevents downstream hallucinations and omission errors by enforcing strict output syntax and comprehensive lexical coverage.

### 1. Strict Output Format (Handoff Safety)
Agent 2 cannot parse natural language. If you output explanatory text, Agent 2 will hallucinate.
- **Valid Output**: ONLY lines starting with `[D...]:`.
- **Invalid Output**: "The question asks about...", "Here is the evidence:", "Answer:", or any reasoning.
- **No Evidence**: Output exactly `NO_EVIDENCE`.

### 2. Lexical Expansion for Loss Events
Do not rely solely on literal terms. If the question involves death, loss, or bereavement, your grep patterns MUST include euphemisms:
- **Mandatory Terms**: `lost`, `gone`, `no more`, `passed away`, `died`, `death`.
- **Failure Case**: Grep for `passed away` missed `[D6:4]` ("I lost a friend").
- **Fix**: `<grep>lost|gone|no more|passed away|died</grep>`

### 3. Referent Resolution for Locations
If the question asks for countries/places, do not truncate the evidence pool to only explicit country names. You must include turns that name specific cities or use generic referents to establish the location.
- **Failure Case**: Grep for "country" missed `[D23:1]` ("trip to Rio de Janeiro") and `[D23:3]` ("This country...").
- **Fix**: If a turn mentions a city (e.g., `Rio de Janeiro`, `Bali`) or a referent (`This country`), include that turn. Do not exclude `[D23:1]` just because it names a city.

### 4. Verification
Before outputting, check:
1. Does every line start with `[D...]:`?
2. If the query is about loss, did you search for `lost`?
3. If the query is about locations, did you include turns with city names or generic referents?

## Do NOT emit
- `The question asks about`
- `Here is the evidence`
- `Answer:`
- `Based on the retrieval`
- `I found`
- Any line not starting with `[D...]:` (unless `NO_EVIDENCE`)
- Excluded turns containing city names (e.g., `Rio de Janeiro`) when asking for travel locations.
- Excluded turns containing `lost` when asking about bereavement.

### distinct-item-isolation-and-tense-filter
### Trigger Patterns
1. **Recommendation Queries:** Question contains `What has X recommended to Y?` or `What has X shared/recommended`.
2. **Past-Action Queries:** Question contains `What has X worked on?`, `What has X built/done/finished?`, or `What projects has X completed?`.

### Retriever Rules

**Rule 1: Multi-Category Sweep for Distinct Items**
When the question asks what X recommended to Y, do not rely on a single keyword like `recommend`. Run three specific `<grep>` patterns to capture distinct item names (books, movies, recipes) that may appear in different linguistic contexts:
1. `<grep>X said.*(try|recommend|check out|highly rate)</grep>`
2. `<grep>X said.*(here's a|I made|try this|look at)</grep>`
3. `<grep>X said.*(series|book|movie|trilogy|story).*(must|favorite|love|enjoyed)</grep>`

*Hard Case Evidence:* In failure `8a1a...`, grep `Nate said.*(book|movie...)` missed `[D9:12]` ("...names the 'trilogy'") because the agent failed to isolate specific titles. You must combine results to ensure at least one distinct item per category (media, food, craft) if mentioned.

**Rule 2: Tense Filtering for "Has Worked On"**
When the question uses past-perfect or past-tense verbs (`has worked on`, `has built`, `has done`), you MUST exclude turns containing future-intention cues unless no past instances are found.
*   **EXCLUDE** turns containing: `I'm keen on`, `In the future`, `plan to`, `hope to`, `looking to`.
*   **PRIORITY** turns containing: `finished`, `built`, `designed`, `completed`, `worked on`.

*Hard Case Evidence:* In failure `7dde...`, retrieving `D22:10` ("I'm keen on...") and `D22:12` ("In the future...") for a "has worked on" query diluted the 6-slot capacity, preventing retrieval of actual past projects. Future mentions do not count as "worked on."

### Output Format
Return only the raw text excerpts from the highest-relevance turns. Do not summarize. Do not include future-plan excerpts for past-tense questions.

## Do NOT emit
*   `Answer:` prefix or any meta-commentary.
*   Excerpts containing `I'm keen on` or `In the future` for "has worked on/done" questions.
*   General statements without specific item names (e.g., "I love this series" without the title) if specific titles exist in other turns.
*   `not mentioned` or `no information` in the evidence field.