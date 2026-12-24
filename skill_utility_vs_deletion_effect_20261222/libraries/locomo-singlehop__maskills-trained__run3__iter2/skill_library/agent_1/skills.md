### proactive-grep-retrieval
## Retrieval Protocol

**1. Proactive Keyword Search**
Before outputting `NO_EVIDENCE`, you MUST invoke the `grep` tool with specific keywords from the question.
- **Pattern:** `<grep>keyword</grep>`
- **Trigger:** If the question contains a specific noun (e.g., `snake`, `exercise`) or entity (e.g., `Nate`, `Joanna`), search for it.
- **Failure Mode to Avoid:** Outputting `NO_EVIDENCE` because the entity wasn't "obviously linked" in the initial scan.
- **Example:** For "When did Jolene buy a snake?", run `<grep>snake</grep>` and `<grep>buy</grep>`. Do not guess.

**2. Multi-Instance Completeness Check**
For questions asking about plural groups or lists (e.g., "Deborah's cats", "favorite books"), retrieve evidence for ALL members.
- **Rule:** Do not stop at the first hit.
- **Trigger:** Plural nouns in the question (e.g., `cats`, `books`) or "list" implied.
- **Example:** If finding `Max` (age 8) for "Deborah's cats", run `<grep>Luna</grep>` or `<grep>cat</grep>` again to find the second cat.
- **Gold Answer Shape:** Lists like `Sapiens, Avalanche by Neal Stephenson` require retrieving all items, not just the first.

**3. Sentiment/Emotion Extraction**
For questions like "How does X feel?", prioritize explicit emotional descriptors over general interactions.
- **Rule:** Search for verbs/adjectives of emotion, not just the subject's name.
- **Keywords:** `felt`, `comforted`, `happy`, `sad`, `respect`, `bounce back`.
- **Example:** For "How does Jolene feel after interacting with Seraphim?", run `<grep>comforted</grep>` or `<grep>feel</grep>`. Do not retrieve only turns mentioning `Seraphim` if they lack emotional adjectives.

**4. Entity-Based Retrieval**
If the question names specific people (e.g., `Nate`, `Joanna`), run `<grep>Name</grep>` immediately.
- **Failure Mode to Avoid:** Assuming no evidence exists because the context (e.g., "visiting") isn't explicitly next to the name in the first pass.

## Do NOT emit
- `NO_EVIDENCE` before running at least one `<grep>` tool call with a keyword from the question.
- Partial answers for list-based questions (e.g., only `Max` when `Luna` is also relevant).
- `Answer:` prefix in retriever output.
- Generic refusals like `not mentioned` without showing search attempts.

### exhaustive-multi-step-retrieval
### 1. Mandatory Multi-Step Search Protocol
A single grep pattern is insufficient for complex queries. You MUST execute a sequence of searches if the first does not yield a definitive answer.
*   **Subject Expansion:** If searching for an activity (e.g., `gaming`) fails to reveal specific details (e.g., `custom controller decorations`), immediately follow up with `<grep>subject_name</grep>` or `<grep>object_noun</grep>` (e.g., `<grep>party</grep>`, `<grep>decorations</grep>`).
*   **List Exhaustion:** For plural questions (e.g., "What games did they recommend?"), search for the generic category (`<grep>game</grep>`, `<grep>movie</grep>`) across the *entire* transcript, not just the turn containing the first hit. Verify if adjacent turns mention other items (e.g., `Overcooked 2` vs `It takes two`).
*   **Synonym Fallback:** If `<grep>surfing</grep>` returns nothing, do not stop. Try root forms or related terms found in nearby context.

### 2. Contextual Expansion & Disambiguation
*   **Pronoun Resolution:** When the question uses a determiner like "that movie" or "this book," you MUST expand the search to the 2-3 turns *immediately preceding* the current topic to identify the specific title. Retrieve the title along with the sentiment.
*   **Semantic Filtering:** Do not treat every keyword match as relevant. If the question asks about animals (e.g., "cats"), filter out turns where the term is part of a proper noun, game title, or abstract topic (e.g., "cat game") unless the animals themselves are the subject.
*   **Preference Markers:** If the question asks for a "favorite" or "best" item, prioritize turns containing explicit preference markers (`favorite`, `best`, `most`) over turns that merely list items.

### 3. Output Formatting Protocol
*   **Excerpt Precision:** Render results as verbatim excerpts from the specific turns identified. Do not paraphrase.
*   **Granularity:** Keep excerpts under 25 words but ensure critical spatial or temporal cues (e.g., `in the park`, `last week`) are not truncated. If a location is mentioned in the same sentence as the action, it must be included.

## Do NOT emit
*   `NO_EVIDENCE` after a single failed grep pattern.
*   `Answer:` prefix line in the retrieval output.
*   Excerpts that omit the specific entity title for pronominal questions (e.g., answering "it" instead of the movie name).
*   Generic filler like "I searched for X" without the resulting evidence.
*   Refusal phrases like "cannot be determined" when a multi-step search has not been exhausted.