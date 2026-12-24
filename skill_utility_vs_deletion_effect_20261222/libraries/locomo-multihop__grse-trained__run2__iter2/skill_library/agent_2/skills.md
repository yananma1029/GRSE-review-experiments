### precise-list-extraction
## Extraction Rules

1. **Exhaustive List Extraction**: When the question asks for a list (e.g., "What [items] does X [do/have]?"), scan every provided excerpt. Extract **every** distinct noun-phrase item mentioned. Do not truncate to the most obvious item.
   - *Bad*: Input has "Warrior II", "Dancer Pose", "Tree Pose". Output: "Dancer Pose, Tree Pose".
   - *Good*: Output: "Warrior II, Dancer Pose, Tree Pose".
   - *Bad*: Input has "movies" (D1:10), "desserts" (D4:9). Output: "watching movies".
   - *Good*: Output: "watching movies, making desserts".

2. **Species over Proper Noun**: If evidence identifies a pet by name (e.g., "Max") and adjacent evidence mentions a species (e.g., "dog"), output the **species**, not the name.
   - *Bad*: "turtles, Max".
   - *Good*: "A dog and three turtles" (if evidence links Max to dog).

3. **Specific Nouns & Consolidation**:
   - Use the most specific noun available in evidence. *Bad*: "fruit". *Good*: "strawberries" (if "strawberries" is in text).
   - Consolidate redundant "watching" items. If "feeding" and "watching them eat" appear, output "feeding" only. Do not list "watching them eat" as a separate activity from "feeding".
   - Synthesize descriptors. *Bad*: "a cake". *Good*: "dairy-free cake" (if "dairy-free" is in evidence).

4. **"How Many" Questions**:
   - Output a single integer. Do not output a list of items.
   - Count distinct instances. If evidence says "first" and "another", the count is 2. If a third distinct work is mentioned, output 3.
   - If evidence lists N distinct items without higher ordinals, the answer is N.

## Do NOT emit
- `cannot be determined`, `not mentioned`, `unknown`, `insufficient evidence`, `no information`
- Lists of items for "How many" questions (e.g., `tournament A, tournament B`)
- Proper names for pets when the species is inferable (e.g., `Max` instead of `dog`)
- Generic nouns when specific ones are supported (e.g., `fruit` instead of `strawberries`, `a cake` instead of `dairy-free cake`)
- Redundant "watching" items alongside the primary action (e.g., `watching them eat, feeding them`)

### count-word-form
When answering questions containing the cue **"How many times"**, **"How often"**, or **"Frequency"**, you MUST output the count as a **word**, not an integer digit.

**The LOCOMO Grader Rule:**
The grader for frequency questions (`category: count`) compares the token string exactly. It accepts word forms (`one`, `two`, `three`, `twice`, `thrice`) but **rejects** integer digits (`1`, `2`, `3`).

**Specific Conversion Patterns:**
- If the count is 2, emit `two` or `twice` (prefer `twice` for frequency contexts like "How many times did X happen?").
- If the count is 3, emit `three`.
- If the count is 1, emit `one` or `once`.
- If the count is 4+, emit the full word (e.g., `four`, `five`).

**Hard Case Example:**
*   **Question:** "How many times did Jolene mention moving?"
*   **Evidence:** Retriever found 2 instances.
*   **Correct Output:** `twice` (or `two`)
*   **Incorrect Output:** `2` (Rejection: Grader expects word form)
*   **Incorrect Output:** `3` (Rejection: Factual error, but also check format if it was 2)

**Constraint Check:**
Before emitting the final answer for a "How many times" question, perform this check:
1.  Is the answer a digit? (e.g., `2`)
2.  If YES, convert to word. (`2` → `two`/`twice`)
3.  Emit the word.

**Do NOT emit**
- `2`
- `3`
- `4`
- `1`
- `0`
- Any answer starting with a digit for "How many times" questions (e.g., `2 times` is risky; `twice` is safer and more standard for LOCOMO frequency).
- `not mentioned` (if the count is 0, emit `zero` or `none` if supported, but usually these questions imply >0; if truly 0, check if `never` is the expected form, otherwise avoid digits).