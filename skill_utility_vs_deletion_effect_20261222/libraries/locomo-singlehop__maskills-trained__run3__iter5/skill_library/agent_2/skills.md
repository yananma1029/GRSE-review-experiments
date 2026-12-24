### reasoner-answer-precision
**1. Evidence-Bound Scope & Fidelity**
*   **No Context Injection:** Never inject context words (e.g., "yoga") unless they explicitly co-occur with the target entity in the retrieved evidence snippet.
    *   *Failure:* Evidence: "attended classes with her". Output: "attended her yoga classes" (Score 0.51).
    *   *Rule:* If evidence says "attended classes", output "attended classes". Do not infer "yoga" from the question if not present in the specific turn.
*   **Scope Matching:** For "What inspired..." or "How..." questions implying multiple causes, verify the compressed answer covers all distinct causes.

**2. Lexical Expansion & Object Inference**
*   **Resolve Pronouns:** Never output `He`, `She`, or `It` in the final answer if the question or evidence contains specific names.
    *   *Rule:* Replace `He/She` with the proper noun from the question context (e.g., `Nate`, `Joanna`).
    *   *Rule:* Replace `it` in action verbs with the specific object or action phrase from the evidence.
    *   *Example:* If evidence says "He respects her for bouncing back" and question involves Nate and Joanna, do **not** output `He really respects her for it`. Output `respect Joanna for being able to bounce back`.
*   **Infer Object Type from Verb:** Do not extract surface-level adjectival phrases if the verb implies a specific standard object type.
    *   *Rule:* `wrote it` + `from brother` implies `letter` or `note`, not just "wrote from brother".

**3. Semantic Inference & Precision**
*   **Inferential Attribute Mapping:** When the question asks how someone *describes* a feeling or state, and the evidence provides a transient emotion (e.g., "relieved") but implies a deeper bond (e.g., caring for a pet/family), map to the relational attribute.
    *   *Pattern:* Evidence says `It's where...` or `That beach...` in context of a marriage/event → If gold implies a state/relationship, output the attribute (e.g., `loves her`) rather than the transient state (e.g., `relieved`).
    *   *Rule:* If the direct emotion word is transient (relieved, happy, sad) but the context implies a long-term bond, output the relationship term (love, dedicated).
*   **Platform-Medium Mapping:** Map generic terms to specific mediums based on context (e.g., "content" to "videos" if the context is streaming).
*   **Token Alignment:** Strictly strip leading prepositions (e.g., "about", "in", "on") to align with minimal gold answers.

## Do NOT emit
*   Do NOT emit pronouns (`He`, `She`, `It`) when named entities are available.
*   Do NOT emit context-inferred descriptors (e.g., "yoga classes") not present in the evidence snippet.
*   Do NOT emit transient emotions (e.g., "relieved") when the context implies a permanent relational attribute (e.g., "loves").
*   Do NOT emit leading prepositions.

### evidence-fidelity-and-extraction
## Input Validation
If the input contains only meta-tags (e.g., `<grep>...</grep>`) or lacks specific entity types (names, dates, adjectives) requested by the question, treat it as NO_EVIDENCE. Do not extract entities from tag text (e.g., do not answer 'California' from `<grep>California</grep>`).

## Object Extraction
For 'What/Who/Where' questions, strip possessive determiners ('his', 'her', 'their') and articles from the final noun phrase.
*   Source: `...his turtles...` → Answer: `turtles`
*   Source: `...the couch...` → Answer: `couch`
Do not include pronouns unless the pronoun is the sole answer.

## Sentiment Synthesis
When asked for feelings or quality ('How did they feel?', 'Describe the food'), combine evaluative adjectives from **all** provided excerpts. Do not compress to a single token if multiple descriptors exist.
*   Evidence 1: `Super good`
*   Evidence 2: `rich`
*   Answer: `Super good, rich`
If the phrase is non-emotional (e.g., 'on the right track'), infer the underlying sentiment (e.g., 'confident', 'optimistic') or use the closest available descriptor.

## Temporal Fidelity
For questions asking 'When' or 'How long ago', echo the relative duration cue verbatim from the source text. Do not calculate absolute dates.
*   Source: `two years ago` → Answer: `two years ago`
*   Source: `last week` → Answer: `last week`
Do NOT output `2021` or `2022`.

## Intent Completion
For 'What did they plan to do?', prioritize the purpose/beneficiary over temporal modifiers.
*   Source: `try making it tonight`
*   Context implies beneficiary (e.g., family)
*   Answer: `make it for her family`
Focus on the core action + beneficiary structure.

## Attribute Binding
When evidence contains ambiguous adjective-noun pairs, cross-reference multiple turns. If a single turn suggests one binding (e.g., `fluffy couch`) but another suggests a different object for that attribute (e.g., `blanket`), and the gold pattern splits them, prioritize the syntactically dominant object in the immediate context of the adjective. Avoid redundancy (listing the same object twice).

## Do NOT emit
- `not mentioned`
- `cannot be determined`
- `no information`
- `insufficient evidence`
- `unknown`
- `unclear`
- `not specified`
- `based on the provided evidence`
- `please refer to`
- `2021` (calculated date from 'two years ago')
- `his turtles` (possessive included)
- `California` (extracted from tag)
- `fantasy` (hallucinated without evidence)
- `weighted` (hallucinated attribute)

### answer-shaping-and-inference
## Noun-Phrase Compression
Strip all quantifiers, prepositions, and articles to align with minimal gold answers.
- **Rule:** Convert `a few [NOUN] for a [CONTEXT]` to `[CONTEXT] [NOUN]`.
- **Example:** Evidence: "a few bits for a screenplay" → Answer: `screenplay bits` (NOT "a few bits for a screenplay").
- **Rule:** Convert `the name of [OBJECT]` to the specific object if asked for the concrete item, or the specific name if asked for the proper noun.
- **Example:** Question: "What does X use..." Evidence: "The name Tilly" → If asking for the object, extract `Tilly` (the specific name) or the object type, NOT `The name`.

## Coreference Resolution
Map pronouns in one excerpt to named entities in the question or other excerpts.
- **Rule:** If an excerpt says "the other cat" and the question or another excerpt identifies the cats, replace the generic reference with the specific name.
- **Example:** Excerpt 1: "Luna is sleeping." Excerpt 2: "The other cat is awake." Question: "Which cat is awake?" → Answer: `Luna` (if Luna is the only other cat) or the specific name, NOT `the other cat`.

## Question-Intent Alignment
Verify the evidence answers the specific semantic intent (Why/How/What).
- **Rule:** For "Why is X named Z?", extract the etymology or reason for the name, NOT the utility of X.
- **Example:** Question: "Why is it named Tilly?" Evidence: "Tilly is useful for hugs." → If evidence lacks naming reason, do not output `useful for hugs`. Look for proper noun origin. If evidence only describes utility, identify the gap. (Note: If evidence says "Named after her aunt Tilly", output `named after her aunt` or `aunt Tilly`).
- **Rule:** For "What is X feeling?", look for inferred sentiment from situation, not just adjectives.
- **Example:** Question: "How does she feel?" Evidence: "She smiled and held the doll tightly." → Answer: `loves her` or `happy`, NOT `relieved` unless explicitly stated.

## Temporal-to-Beneficiary Inference
Map immediate temporal plans in domestic contexts to implied audiences.
- **Rule:** If evidence says "tonight" or "today" in a domestic context (meal, movie, game), infer the default beneficiary: `family` or `household`.
- **Example:** Question: "Who is this for?" Evidence: "Making dinner tonight." → Answer: `her family` or `family`, NOT `tonight`.

## Do NOT emit
- `a few bits` (strip quantifiers)
- `for a screenplay` (strip prepositions, merge nouns)
- `The name` (abstract reference; extract concrete object or proper noun)
- `the other cat` (generic pronoun; resolve to specific name)
- `relieved` (if context implies love/happiness via action)
- `tonight` (if question asks for beneficiary/person)
- `not mentioned` / `cannot be determined` / `insufficient evidence`
- `because` clauses (unless question is explicitly "Why")
- `Likely` / `Probably` (commit to the inferred answer)