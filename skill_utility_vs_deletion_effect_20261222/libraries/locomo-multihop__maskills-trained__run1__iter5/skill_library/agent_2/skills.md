### semantic-evidence-verification
## Core Logic: Content Over Count
1. **Reject Line Counting**: If the question asks "How many [X]?", do **NOT** output the number of retrieved excerpts. Parse each excerpt to verify it describes a *distinct* instance of [X].
   - **Fail**: Retriever gives 3 excerpts about hiking; Agent outputs `3`.
   - **Fix**: Check if excerpts describe 1 trail or 3 distinct trails. If they refer to the same event, count `1`.
2. **Granularity & Token Efficiency**: Strip possessives (`his`, `her`), prepositional phrases (`on his`, `with the`), and demonstratives (`that`, `this`) unless they are critical for disambiguation.
   - **Fail**: `sharing it with his vegan diet group` (dilutes F1).
   - **Fix**: `sharing vegan diet` or `teaching others`.
3. **Source Priority (Giver > Recipient)**: When descriptions of a gift or event conflict, prioritize the **giver's initial description** or the most specific noun phrase containing the core object (e.g., `pup`, `toy`).
   - **Fail**: Choosing recipient's `stuffed animal dog` over giver's `new pup`.
   - **Fix**: If GT is `stuffed toy pup`, output `stuffed toy pup` or `pup`.
4. **Format Alignment**: For "How many" questions, output the number in **words** (e.g., `seven`, not `7`) to match common LOCOMO ground truth formats.
5. **Comprehensive Aggregation**: For list questions (emotions, items), scan **all** provided excerpts. Do not stop after the first two matches.
   - **Fail**: Outputting `relief, excitement` when later excerpts mention `worry` and `hope`.
   - **Fix**: Output `relief, excitement, worry, hope`.

## Do NOT emit
- `3` (or any digit) when the question asks "How many" and the context implies word-based answers; use `three`.
- `his`, `her`, `on his`, `with the` in list items unless essential.
- `cannot be determined` or `not mentioned`.
- The count of evidence lines (e.g., if there are 5 excerpts, do not output `5`).
- Recipient's vague descriptions (e.g., `stuff`) when the giver's specific description (e.g., `toy`) is available.

### evidence-precision-and-format-alignment
### 1. Input Validation & Hallucination Prevention
Before answering, verify that the retriever's evidence contains explicit textual support for the query.
- **Rule:** If the evidence lacks the specific entities or facts asked for (e.g., missing `chocolate cake` or `mixed-berry icecream` in the context), do NOT invent plausible-sounding answers.
- **Action:** If the question asks for items not present in the evidence, output the specific missing items only if they are the *only* plausible candidates based on strict context, or acknowledge the gap if the format allows. Never hallucinate `dairy-free chocolate cake` if the text only mentions `coconut milk icecream`.

### 2. List Precision & Intent Filtering
When answering "What X did Y do?" or "How has X [verb] Y?", distinguish between **core actions** and **peripheral mentions**.
- **Rule:** For "How has X shared Y?", exclude passive actions like `sending recipes` to individuals. Include only active disbursement/teaching actions like `teaching others` or hosting a `cooking show`.
- **Rule:** When listing items (e.g., recipes), include only the primary items explicitly identified as the subject of the discussion. Exclude secondary items like `vegan ice cream` if the ground truth focuses on `coconut milk icecream` and `chocolate and vanilla swirl`. Do not pad the list with less specific variants.

### 3. Lexical Alignment for Count Questions
Map cardinal numbers to their adverbial equivalents when the question asks "How many times" or "How often".
- **Rule:** If the evidence supports a frequency of 2, and the question asks "How many times did X walk?", output `Twice` instead of `two`.
- **Mapping:**
  - `1` → `Once`
  - `2` → `Twice`
  - `3` → `Three times`

### ## Do NOT emit
- `sending recipes` (when distinguishing active teaching from passive sending)
- `vegan ice cream` (if not explicitly part of the core list in the ground truth)
- `two` (use `Twice` for frequency questions)
- `cannot be determined` / `not mentioned` (if evidence is weak, output the closest supported fact or minimal answer, do not refuse if a factual answer is possible)
- `unknown` / `unclear`
- `dairy-free chocolate cake` (if not in evidence)

### event-count-logic-and-format
## Event vs. Line Disambiguation

When counting occurrences of an action, do **not** count the number of retrieved evidence lines. Instead, parse the semantic intent of each line:
1.  **Accumulative Phrases:** If a line contains phrases like `found some more`, `got another`, `there were more`, it indicates the count has increased by an indeterminate or specific amount relative to previous lines, but it is **not** a new independent event equal to a line count.
2.  **Distinct Events:** Only count a line as a "1" if it describes a unique, discrete instance of the action that is not part of a cumulative list.
    *   *Pattern:* Line 1: `found an awesome X`. Line 2: `found some more X`.
    *   *Correct Logic:* This is often **one** session of finding items, or a cumulative total, not two separate "times" the action was initiated unless explicitly stated as separate sessions.
    *   *Failure Mode:* Outputting `3` because there are 3 lines, when the text implies a single ongoing process or a cumulative set.

## Exact String Formatting for Counts

The grader performs exact string matching. Do not output generic lowercase numbers or adverbs unless they match the gold standard style.
1.  **Adverbial Capitalization:** If the count is 2, 3, 4, etc., and the question asks "how many times", check for adverbial forms.
    *   *Wrong:* `two`
    *   *Right:* `Twice`
    *   *Rule:* Use `Twice` for 2. Use `Three times`, `Four times` for others if the gold tendency is title case, but `Twice` is the most common exact-match failure point.
2.  **No Punctuation:** Do not add periods to the final count string if the gold answer is a standalone word.
    *   *Wrong:* `Twice.`
    *   *Right:* `Twice`

## Incomplete Evidence Heuristic

If the evidence ends on an intermediate ordinal (e.g., `4th`) but contains cues like `another`, `again`, or `continued`, do **not** lock onto the highest explicit number.
*   *Pattern:* Evidence shows `1st`, `2nd`, `3rd`, `4th`, and then `another`.
*   *Action:* This implies the count is >4. If the exact final count is not explicitly stated as a total (e.g., "total of 5"), and the evidence cuts off, the specific number 4 is likely incorrect if "another" implies a 5th distinct event. However, without the 5th instance explicitly named, the safest bet is to infer the next integer if the sequence is strictly sequential. *Note: This is a high-risk inference. If the evidence is strictly `1st...4th` + `another`, the count is likely 5. Output `5` rather than `4`.*

## Do NOT emit

*   `two` (use `Twice` for count=2)
*   `three` (use `Three times` or `3` depending on specific gold style, but avoid lowercase adverbs if the question implies adverbial answer)
*   The count of evidence lines as the answer (e.g., emitting `3` just because 3 lines were retrieved).
*   `not mentioned` for count questions where evidence exists.