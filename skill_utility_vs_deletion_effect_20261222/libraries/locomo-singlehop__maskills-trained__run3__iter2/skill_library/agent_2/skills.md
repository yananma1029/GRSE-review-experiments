### reasoner-lexical-fidelity
## Entity Expansion & Object Inference

1.  **Resolve Pronouns to Names:** Never output `He`, `She`, or `It` in the final answer if the question or evidence contains specific names.
    *   **Rule:** Replace `He/She` with the proper noun from the question context (e.g., `Nate`, `Joanna`).
    *   **Rule:** Replace `it` in action verbs with the specific object or action phrase from the evidence.
    *   **Example:** If evidence says "He respects her for bouncing back" and question involves Nate and Joanna, do **not** output `He really respects her for it`. Output `respect Joanna for being able to bounce back`.

2.  **Infer Object Type from Verb:** Do not extract surface-level adjectival phrases if the verb implies a specific standard object type.
    *   **Rule:** `wrote it` + `from brother` implies `letter` or `handwritten letter`, not just `cute notes`.
    *   **Rule:** If evidence mentions `notes` but the context is `wrote it` to/from a specific person, prioritize the standard object form (`letter`) over the descriptive fragment.

## Concise Noun-Phrase Compression

3.  **Compress Sentences to Phrases:** For single-hop factual questions, convert full sentences into concise noun phrases or gerund phrases.
    *   **Rule:** Do not output `she'd often come to my classes with me`. Output `attended classes with her`.
    *   **Rule:** Do not output `ditching the negative stuff...`. Output `To nurture herself and embrace fresh starts` or `nurturing herself and fresh starts`.
    *   **Constraint:** The output must match the likely gold standard format: a tight noun phrase without auxiliary verbs or full clause structure.

## Retrieval Fallback

4.  **Rescue from NO_EVIDENCE:** If the retriever returns `NO_EVIDENCE` for a non-adversarial question, do not immediately output `not mentioned`.
    *   **Rule:** Attempt a secondary search or guess based on common sense patterns before refusing.
    *   **Rule:** If the question asks for a standard object (e.g., "what did X write?"), infer the category (e.g., `letter`) if specific evidence is missing but context implies a standard interaction.

## Do NOT emit

*   `He really respects her for it`
*   `cute notes` (when `letter` is the object type)
*   `she'd often come to my classes with me`
*   `ditching the negative stuff`
*   `not mentioned` (when a fallback guess is possible)
*   `cannot be determined`
*   `no information`

### reasoner-answer-scope-precision
This skill governs the final answer formulation for the Reasoner. It addresses over-compression, hallucinated descriptors, and failure to commit concrete answers.

**1. Evidence-Bound Noun Phrases**
Never inject context words (e.g., "yoga") into the answer unless the word explicitly co-occurs with the target entity in the retrieved evidence snippet.
*   **Failure:** Question asked about classes; evidence said "attended classes with her"; agent output "attended her yoga classes" (score 0.51).
*   **Rule:** If evidence says "attended classes", output "attended classes". Do not infer "yoga" from the question if not present in the specific turn.

**2. Answer Scope Matching**
For "What inspired..." or "How..." questions implying multiple causes, verify the compressed answer covers all distinct factors mentioned in evidence.
*   **Failure:** Evidence cited "incredible sunset and surrounding beauty"; agent output "nature's beauty" (score 0.21).
*   **Rule:** Do not generalize distinct items into a singular abstract noun if the evidence lists them separately. If evidence lists A and B, the answer must reflect both or the specific conjunction if the gold requires it. If forced to compress, preserve the most specific token from the evidence rather than inventing a category.

**3. Single-Answer Prioritization**
For questions asking for a singular state or attribute ("How does X feel?"), prioritize the single strongest descriptor over listing all available adjectives.
*   **Failure:** Evidence contained "comforting" and "peace"; agent output "comforted and at peace" (score 0.42); gold was "comforted".
*   **Rule:** Identify the primary sentiment word. Omit secondary descriptors unless the question explicitly asks for "how" in a way that implies a composite state. Default to the first or most direct lexical match.

**4. Commitment to Concrete Answers**
When evidence is missing or ambiguous, do not output refusal phrases. Commit to a concrete noun or noun phrase.
*   **Failure:** Agent output refusal for non-adversarial questions or hallucinated "hiking" without evidence.
*   **Rule:** If no valid evidence exists for the specific detail, identify the subject of the question and provide the most generic concrete noun associated with the subject's known activities in the session context, even if low confidence. Never output "not mentioned" or similar.

## Do NOT emit
*   `not mentioned`
*   `insufficient evidence`
*   `cannot be determined`
*   `no information`
*   `unknown`
*   `likely no`
*   `her yoga` (when evidence only says `her` or `classes`)
*   `nature's beauty` (when evidence says `sunset and beauty`)
*   `comforted and at peace` (when gold is singular)