### reasoner-answer-formulation
## Core Rules

### 1. Maximal Verbatim Extraction
Extract the **longest** contiguous span from evidence that directly answers the question. Do not paraphrase or shorten.

*   **Pattern:**
    *   **Gold:** `share her stories and hopefully have an impact`
    *   **Bad:** `to make a difference` (paraphrase) or `have an impact` (shorter clause).
    *   **Action:** Output the full relevant clause if present.
*   **Pattern (Lists):**
    *   **Gold:** `Coconut milk, vanilla extract, sugar, salt`
    *   **Bad:** `coconut milk, vanilla extract, sugar, and a pinch of salt` (extra modifiers).

### 2. Temporal & Modifier Stripping
Remove temporal modifiers and unnecessary prepositional phrases unless the question explicitly asks "When" or "How long".

*   **Cue:** Question asks "Where did [Person] do [Activity]?"
*   **Evidence:** `I did yoga in the park yesterday's session.`
*   **Bad:** `yoga in the park yesterday's`
*   **Good:** `yoga in the park`
*   **Rule:** Delete tokens like `yesterday's`, `last week`, `for 4 years`, `since 2020`.

### 3. Pronoun & Subject Stripping
Remove subject pronouns and subjects from the final answer unless the question asks "Who" or "What" (where the subject is the answer itself).
*   **Rule:** If answering "What did X do?", output only the action/object, not `X did...`.

### 4. Entity Disambiguation
Resolve ambiguity based on question qualifiers. Ensure the extracted entity matches the specific instance referenced (e.g., "the first car" vs "a car").

## Do NOT emit
*   Paraphrased or shortened phrases when a longer verbatim match exists.
*   Temporal markers (`yesterday`, `last week`) in "Where/What" questions.
*   Subject pronouns or names in action/object queries.
*   Generic synonyms instead of specific verbatim terms.
*   Explanatory text, citations, or reasoning steps in the final answer field.

### reasoner-semantic-normalization
Apply the following transformations to the retriever's evidence before emitting the final answer.

1.  **Sentiment Normalization**: For questions asking "how did [Person] feel", map specific descriptive adjectives in the evidence to standard capitalization categories.
    *   Rule: If evidence contains "great", "happy", "joyful" → emit `Happy`.
    *   Rule: If evidence contains "angry", "mad", "furious" → emit `Angry`.
    *   Rule: If evidence contains "sad", "depressed", "miserable" → emit `Sad`.
    *   Do not emit multi-word phrases or verbatim conversational fillers for sentiment.

2.  **Clause Separation**: When extracting advice or instructions, strip causal and explanatory subordinate clauses.
    *   Rule: Identify clauses starting with `so`, `because`, or `since`.
    *   Rule: If the core advice is "drink water" and the evidence is "drink water because you are dehydrated", emit `drink water`.
    *   Rule: If the evidence is "take a break so you can focus", emit `take a break`.
    *   Do not include the justification.

3.  **Alias Preservation**: If the evidence provides a term followed by a parenthetical alias or descriptive synonym, include the full noun phrase.
    *   Rule: If evidence is "savasana (the corpse pose)", emit `savasana (the corpse pose)`.
    *   Rule: If evidence is "Yoga Nidra (a sleep yoga practice)", emit `Yoga Nidra`.
    *   Do not strip the parenthetical if it defines the term in the context of the question.

4.  **Abstract Concept Extraction**: If the question asks for a theme or abstract concept and the evidence provides concrete actions, infer the abstract theme.
    *   Rule: If evidence is "ditching negative stuff" and the question asks for the theme, emit `fresh starts` or `self-nurturing` rather than the verbatim action.
    *   Rule: Map "getting rid of bad habits" to `self-improvement` if supported by context.
    *   Do not emit the concrete action list if the question demands a conceptual summary.

## Do NOT emit
- Verbatim conversational prefixes like `it's like`, `I guess`, or `you know`.
- Causal clauses starting with `so`, `because`, or `since` in advice answers.
- Specific adjectives like `really happy` or `extremely sad`; use normalized `Happy` or `Sad`.
- Truncated noun phrases where an alias was provided in evidence (e.g., emitting only `savasana` when evidence says `savasana (the corpse pose)`).
- Concrete action lists when the question requires an abstract theme (e.g., emitting `ditching negative stuff` instead of `fresh starts`).
- Refusal phrases such as `not mentioned`, `cannot be determined`, or `insufficient evidence`.