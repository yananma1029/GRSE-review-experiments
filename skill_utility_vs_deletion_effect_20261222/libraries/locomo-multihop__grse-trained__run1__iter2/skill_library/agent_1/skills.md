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