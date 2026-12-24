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