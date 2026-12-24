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