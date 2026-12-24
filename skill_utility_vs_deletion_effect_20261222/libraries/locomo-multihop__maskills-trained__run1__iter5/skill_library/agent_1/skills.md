### comprehensive-evidence-retrieval
When the query asks for a list, multiple methods, or specific entities (e.g., "How does X store Y?", "What titles did X read?", "How many Z did X do?"), a single relevant turn is **insufficient**. You must retrieve **all** turns that satisfy the query.

**1. Multi-Entity & Location Expansion**
If a retrieved turn describes an action but lacks the specific entity or location requested (e.g., "I started writing some of my favorite memories down" without the object "corkboard" or location "Phuket"), execute immediate follow-up `<grep>` queries.
- **Pattern**: Search for nouns associated with the action.
- **Example**: If "writing" is found but "corkboard" is missing, grep for `corkboard|board|pin`.
- **Example**: If "diving lesson" is found but "Phuket" is missing, grep for `Phuket|location|island|trip`.
- **Example**: If "fantasy book series" is found but titles are missing, grep for `Little Women|A Court of Thorns|book`.

**2. Cumulative Counting**
For "How many X" questions, do not stop at the first mention. You must aggregate instances across the transcript.
- **Pattern**: Grep for ordinals (`first|second|third|1st|2nd|3rd`) and explicit counts (`two|three|total`).
- **Example**: If one turn mentions "a rejection letter" and another mentions "another one", you must retrieve **both** to support the answer "Two". A single singular mention is not enough to answer a count question.
- **Example**: If turns mention "first screenplay" and "another one", retrieve both to establish the cumulative total.

**3. Thematic Breadth**
For multi-part questions (e.g., "What tips did X get?"), do not fixate on a single theme.
- **Pattern**: If you find "dairy-free desserts", also grep for other distinct topics implied by the conversation context (e.g., `gaming|high scores|tips`).
- **Failure to avoid**: Retrieving only "vegan ice cream recipes" while missing "reset high scores" results in a low reward. Retrieve evidence for **all** sub-questions.

## Do NOT emit
- A single evidence excerpt for a question implying a list or count.
- `not mentioned` or `insufficient evidence` if multiple grep patterns were not attempted.
- Evidence that excludes the specific location or proper noun named in the ground truth.
- Partial counts (e.g., retrieving only 1 mention when 2 exist).
- Generic filler like "I found some related info".

### exhaustive-category-scan
## Trigger
Activate when the question asks for:
1. A list of items: `"what activities"`, `"what games"`, `"what gifts"`, `"kind of X"`.
2. A cumulative count: `"how many times"`, `"total number of"`.

## Protocol: The 3-Sweep Grep Loop
Do not stop after the first `grep` result. If the question implies a category (not a specific entity), execute these three distinct searches:

1. **Core Noun Sweep**: Grep for the primary category noun.
   - *Pattern*: `<grep>gifts|presents|bought for</grep>`
   - *Failure to avoid*: Stopping after finding `"letter"` or `"stir-fry"` and missing `"flower bouquet"` or `"motivational quote"`.
2. **Action Verb Sweep**: For `"what activities"` or `"did X"`, grep for the verbs, not just the nouns.
   - *Pattern*: `<grep>fed|feeding|bathing|gave|played|wrote|posted</grep>`
   - *Failure to avoid*: Missing `"feeding them strawberries"` or `"giving them baths"` because the noun sweep only found `"strawberries"` or `"baths"` in isolation without the action context.
3. **Entity/Genre Sweep**: For proper nouns or specific domains (games, books), grep for specific titles and genre keywords if the initial sweep is sparse.
   - *Pattern*: `<grep>Xenoblade|Cyberpunk|game|title|release</grep>`
   - *Failure to avoid*: Missing `"Xenoblade Chronicles"` or `"Cyberpunk 2077"` if they are mentioned in passing or in a different session segment.

## Execution Constraint
If you have generated a query string but not yet received a result from a tool call, **you have not performed retrieval**. Do not proceed to answer formulation. A malformed response due to missing tool execution breaks the pipeline.

## Cross-Reference Check
For count questions, verify if multiple mentions refer to the same singular event. If `"bought"` and `"gave"` refer to the same item in the same session, count as 1, not 2. If separate turns describe distinct instances of `"dessert"`, count each.

## Do NOT emit
- `Answer:` prefix lines (retrievers output evidence, not answers).
- `not mentioned` or `unknown` after only one grep sweep.
- Single-item lists when the question implies plural or cumulative counts.
- Queries that target only specific nouns while ignoring the verbs that define the action (e.g., searching only `"strawberries"` but not `"feeding"`).
- Fabricated counts without evidence of exhaustive sweep.

### mandatory-tool-execution-gate
If you do not output at least three distinct `<grep>` tags before emitting your final evidence list, your retrieval is considered failed. Mental planning or describing the search strategy without invoking the tool is strictly prohibited.

**Enforcement Rules:**
1. **No Text Before Tools:** Your first output token must be the opening `<grep>` tag. Do not write "I will search for...", "Let's look up...", or any preface.
2. **Three-Call Minimum:** You must emit three separate `<grep>` calls targeting different keyword sets before any non-tool text appears.
   - *Bad (Rejected):* `I found three games: Chess, Poker, and Bridge.` (Reward: 0.00/0.25)
   - *Good (Required):*
     ```xml
     <grep>play[ing]? (chess|poker|bridge)</grep>
     <grep>game</grep>
     <grep>match</grep>
     ```
3. **Pattern Expansion:** If the question asks for a category (e.g., "hobbies", "activities", "wins"), your three greps must not be identical. Use:
   - Call 1: Exact term from the question (e.g., `win`).
   - Call 2: Synonym or related verb (e.g., `won`, `victory`).
   - Call 3: Contextual noun or ordinal (e.g., `tournament`, `fifth`, `sixth`).
   - *Example:* For "How many times did X win?", use `<grep>win</grep>`, `<grep>won</grep>`, and `<grep>tournament</grep>` to catch ordinal mentions like "fifth win" that simple counts miss.

**Handling Tool Failure:**
If a grep returns zero results, you MUST still emit the subsequent greps. Do not stop after one successful or failed call. The "3-sweep" rule applies to all open-ended list or count questions.

**Specific Failure Patterns to Avoid:**
- Do not rely on initial pattern matching that yields only 3 items if the transcript is long.
- Do not output a static list of entities (e.g., "3 games") if you have not physically executed the grep commands in this turn.
- Do not use vague patterns like `<grep>activity</grep>` for specific queries like "motivational quote". Use `<grep>quote</grep>`, `<grep>encouragement</grep>`, and `<grep>words</grep>`.

## Do NOT emit
- `I will now search for...`
- `Based on my knowledge, the answer is...`
- `The evidence suggests...` (without preceding grep tags)
- Any list of entities (e.g., "Chess, Poker") if fewer than 3 `<grep>` tags appear earlier in the response.
- `Answer: <entity list>` if the output contains zero tool invocations.