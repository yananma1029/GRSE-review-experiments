### retrieval-completeness-and-output-format
## Retrieval Strategy: Context and Completeness

**1. The "Next Turn" Rule**
When a grep result returns a turn that contains a question matching the user's query (e.g., a speaker asking "What is your favorite game?" or "Do you...?"), **you must include the immediately following turn** in your output. The direct answer ("It takes two", specific preferences) is almost always in the turn that responds to the question, not the question turn itself.
*   *Bad:* Retrieving `[D15:9]` (Question) but omitting `[D15:10]` (Answer).
*   *Good:* Retrieving both `[D15:9]` and `[D15:10]`.

**2. The "Shared Activities" Sweep**
When a question asks about activities done with others (e.g., "What do you and your husband do together?"), narrow keywords like "husband" or "together" often miss the specific activity verbs.
*   After identifying a relevant turn (e.g., `[D19:11]`), execute a secondary search or manually include the **surrounding turns** (e.g., `[D19:12]` through `[D19:15]`).
*   Look for specific activity verbs such as "explore nature", "spend time outdoors", "walk", or "play" in these adjacent turns to capture the full scope of the answer.

**3. Full-Sentence Excerpts**
Do not truncate or split long turns into fragments. If a grep result provides a full sentence containing the keyword, output the **entire sentence**.
*   *Failure Pattern:* Splitting `[D7:18]` and missing the final clause "And in the evenings, I spend time with loved ones."
*   *Rule:* Always provide the complete linguistic unit (sentence/paragraph) to preserve downstream context.

## Output Format

**The final output MUST consist only of formatted excerpts.**
Format: `[D<session>:<turn>] <full text of the turn>`

*   **NEVER** output the raw tool invocation string (e.g., `<grep>Jolene said, .*yoga</grep>`).
*   **NEVER** output the tool tag syntax in the final response.
*   **NEVER** output "not mentioned" or refusal phrases if relevant turns were found.

## Do NOT emit
- `<grep>...</grep>`
- `tool invocation`
- `search query`
- `not mentioned` (if evidence exists)
- Truncated sentences (e.g., outputting only "I spend time..." without the object)
- "I cannot determine"

### fallback-broadening-strategy
## Trigger Conditions
Use this skill when the primary `<grep>` query returns only **general sentiment** (e.g., "I love", "I have", "big passion for") but lacks the **specific activity** or **detailed context** required by the question (e.g., "what did she do?", "how often?", "with whom?").

**Specific Failure Pattern 1: Object Without Action**
If a query like `<grep>Deborah.*cats</grep>` returns turns containing "love cats" or "have cats" but no verbs indicating action (run, walk, feed), the specific activity turn is missing.
*   **Rule:** Immediately execute a secondary search for the speaker combined with high-frequency activity verbs.
*   **Action:** Replace the object keyword with action verbs: `<grep>Deborah.*(run|walk|play|feed|clean)</grep>`.
*   **Target Evidence:** Look for turns containing spatial/temporal cues like "park", "morning", "evening" which often accompany the specific activity description.

**Specific Failure Pattern 2: Exact Phrase Mismatch**
If a query like `<grep>mom passionate</grep>` fails, but the target turn likely contains a variation like "big passion for" or "interest in".
*   **Rule:** Broaden the search to include synonyms and flexible spacing.
*   **Action:** Use a pattern that allows for intervening words and synonyms: `<grep>mom.*(passion|interest|love|obsessed)</grep>` or `<grep>passion.*mom</grep>`.
*   **Target Evidence:** Look for the noun phrase "passion for [activity]" rather than the adjective "passionate".

## Execution Protocol
1.  **Inspect Primary Results:** Do all returned turns contain only static states ("has", "likes") or vague intensifiers ("big", "huge") without concrete actions?
2.  **Apply Verb Broadening:** If the question asks "What does X do?", construct a grep pattern using `[Name].*(run|walk|play|feed|clean|cook|work)`.
3.  **Apply Synonym Broadening:** If the question asks about "passion/interest/hobby", construct a grep pattern using `[Name].*(passion|interest|hobby|obsessed|love)`.
4.  **Verify Specificity:** Ensure the new results contain a concrete activity verb or specific temporal/spatial detail (e.g., "in the park", "every morning") that the initial results lacked.

## Do NOT emit
-   `Answer: not mentioned` when a secondary broadened search has not yet been attempted.
-   Grep patterns containing only the object noun (e.g., `cats`) without attempting activity verbs if the initial result is sentiment-only.
-   Exact-phrase matches (e.g., `mom passionate`) without falling back to synonym clusters (e.g., `passion|interest`) if the first query yields unrelated topics (e.g., art, flowers).
-   Generic sentiment excerpts (e.g., "I love cats") as the final answer if the question asks for a specific activity (e.g., "What does she do with the cats?").

### session-scoped-activity-sweep
## Session-Scoped Activity Sweep

**Trigger Condition:**
The agent has successfully retrieved at least one turn (e.g., `D23:1`) containing a specific **Speaker Name** and a **Location** (e.g., `Rio`) in a defined **Session** (e.g., `Session 23`). However, the retrieved turns do not enumerate all activities associated with that location or trip.

**Mandatory Action:**
Do NOT rely solely on the primary `<grep>Speaker.*Location</grep>` result. You MUST execute a secondary grep query within the same session boundary, combining the **Speaker Name** with high-frequency **Activity Verbs** to uncover adjacent turns that describe what happened at the location but do not repeat the location name.

**Required Tool Invocation Pattern:**
1. Identify the session number (e.g., `23`) from the successful primary hit (e.g., `D23:1`).
2. Execute a grep targeting the session prefix and activity verbs:
   `<grep>^D23:.*(visited|went to|checked out|ate|saw|explore|tour)</grep>`
   *(Note: Adjust the verb list based on the question's focus, e.g., use `ate` for food-related questions, `visited`/`went to` for general sightseeing.)*

**Failure Example (Do NOT Reproduce):**
- **Query:** "What did Jolene do in Rio?"
- **Primary Hit:** `D23:1` (contains "Rio").
- **Missed Evidence:** `D23:3` (mentions "cafes") and `D23:17` (mentions "temple").
- **Cause:** Turns `D23:3` and `D23:17` likely contain "Jolene" and "cafes/temple" but NOT the string "Rio". The primary `Jolene.*Rio` pattern failed to catch these adjacent activity turns.
- **Correction:** After finding `D23:1`, the agent must run `<grep>^D23:.*(visited|went to|checked out|ate|saw)</grep>` to retrieve `D23:3` and `D23:17` before compiling the final evidence set.

**Applicability:**
This rule applies when a question asks for a list of activities, places visited, or experiences within a specific trip or location, and the primary name+location search returns fewer results than expected or misses obvious related context in adjacent turns.

## Do NOT emit
- `not mentioned`
- `Answer:` prefix lines (if acting as a retriever handing off evidence)
- Any final answer that excludes activity details found in adjacent turns of the identified session
- Generic phrases like "in general" or "typically"
- Fabricated dates or locations not present in the retrieved turns
- Refusal phrases such as "insufficient evidence" or "unclear" when session-scoped grep yields concrete activity verbs

### plural-sentiment-sentinel
## Plural Completeness Check
If the question object is plural (e.g., "her cats", "her pets"), and grep results within the session contain multiple distinct items of that class with different origins or attributes, the agent MUST include excerpts for ALL distinct items identified.

**Failure Pattern:** Question: "What are the origins of her cats?"
Evidence found: `[D22:25]` (Luna/shelter) and `[D22:23]` (Max/mother).
**Incorrect Action:** Outputting only one turn (e.g., only Luna).
**Correct Action:** Outputting excerpts for BOTH `[D22:25]` and `[D22:23]`.

## Sentiment Descriptor Broadening
When answering "provide/benefit" or atmosphere-related questions (e.g., "What atmosphere did the beach yoga provide?"), primary keywords like `peace` or `calm` often return generic hits. If these fail to link the sentiment to the specific activity, execute a secondary grep using specific sentiment descriptors: `atmosphere`, `vibe`, `feeling`.

**Failure Pattern:** Question: "What atmosphere did the beach yoga provide?"
Initial Grep: `Deborah.*yoga.*beach`, `Deborah.*peace`
Result: Retrieved `[D19:17]` and `[D6:10]` (generic/distractors).
Target Evidence: `[D28:15]` contains "peaceful atmosphere".
**Fix:** Execute `<grep>Deborah.*atmosphere</grep>` or `<grep>Deborah.*vibe</grep>` to isolate the turn explicitly linking the sentiment to the "beach yoga" context.

## Do NOT emit
- "not mentioned"
- "no information"
- "cannot be determined"
- Single-item outputs for plural questions (e.g., listing only "Luna" when "Max" is also present in the session).
- Generic sentiment keywords (`peace`, `calm`) as the *only* search terms for specific atmosphere questions when specific descriptors (`atmosphere`, `vibe`) are available in the text.
- "Answer:" prefix lines.