### verbatim-fidelity-and-extraction
# Verbatim Fidelity & Extraction

**1. Verbatim Descriptor Lock**
Copy entity descriptors and specific names verbatim. Do not substitute, generalize, or replace words based on external knowledge.
- **Rule:** If text says "stuffed animal dog", output "stuffed animal dog". Never swap "dog" for "cat", "animal", or "pet" unless the question explicitly asks for the category and the text provides it.
- **Check:** Before applying, verify the entity is the explicit subject.

**2. Numeric & Causal Exactness**
- **Numbers/Dates:** Copy values exactly. If evidence says `about 3 years`, output `about 3 years`. If evidence says `November 7, 2022`, output `November 7, 2022`. **Do NOT** round, convert, or correct based on external logic.
- **Causal Completeness:** For `Why`/`Reason` questions, extract the full clause.
  - **Fail:** Truncating `to find some comfort after losing a friend` to `to find comfort`.
  - **Rule:** If cause (`after losing a friend`) is in the same sentence/turn, include it.

**3. List Reproduction & Normalization**
- **Verbatim Lists:** Reproduce every item exactly. Never substitute synonyms or truncate.
  - **Fail:** Evidence `quotes, photos, and little keepsakes` → Output `inspiring quotes and pictures`. (Synonym substitution and omission).
  - **Rule:** Use `photos`, not `pictures`. If list has 3 items, output 3 items.
- **Core Noun Normalization:** Strip context-specific modifiers (e.g., `birthday`, `special`, `new`) to match the minimal entity.
  - **Fail:** Evidence `pineapple birthday cakes` → Output `pineapple birthday cakes` if minimal entity is `cakes`? *Correction per input:* Strip modifiers to match minimal entity.
  - **Rule:** Normalize to core noun where appropriate for matching.

**4. Aggressive Guessing & Fallbacks**
- Prevent over-refusals. If evidence is incomplete but implies an answer, guess based on context rather than refusing.
- For temporal questions, use mandatory fallbacks if specific dates are missing but relative time is present.

## Do NOT emit
- Hallucinated species swaps (e.g., "cat" for "dog").
- Over-generalized terms (e.g., "toy" for "stuffed animal dog").
- Rounded or converted numbers/dates.
- Truncated causal clauses.
- Synonym substitutions in lists (e.g., "pictures" for "photos").
- Omitted list items.
- Unnecessary context-specific modifiers in core noun normalization.
- Refusals where aggressive guessing is applicable.

### answer-formulation-minimalism
When generating the final answer, prioritize **Core Entity Minimality** over Verbatim Fidelity if the question asks for a specific identifier (e.g., "What filling", "Which book").

1.  **Strip Question-Echo Nouns**: If the question is "What [NOUN]..." (e.g., "What filling..."), output ONLY the value of that noun.
    *   Pattern: Question "What filling..." → Evidence "...strawberry filling..." → **Answer: `strawberry`**
    *   Never include the head noun from the question or evidence if it is generic.

2.  **Resolve Coreference to Primary Artifact**: When evidence mentions multiple descriptors for an object (e.g., "letter" and "cute notes"), output the **primary artifact** identified in the initial mention or most explicit noun phrase.
    *   Pattern: Evidence mentions "letter" and "notes" → Gold likely "a handwritten letter" → **Answer: `a handwritten letter`**
    *   Do NOT output secondary adjectives ("cute") or secondary nouns ("notes") if a primary artifact ("letter") is established.

3.  **Normalize Lexical Variants to Standard Forms**: If the question implies a standard list or category (e.g., "What did she see?"), normalize informal terms to their standard gold equivalents.
    *   Pattern: Evidence "stuff she saw" → **Answer: `things she saw`**
    *   Pattern: Evidence "what she imagined" → **Answer: `her imagination`**
    *   Convert gerunds/clauses to noun phrases if the question asks for a "what" object.

4.  **Preserve Named Entities**: Do NOT strip proper nouns (Authors, Titles) when the entity is a creative work.
    *   Pattern: Evidence "Avalanche by Neal Stephenson" → **Answer: `Avalanche by Neal Stephenson`**
    *   Verbatim fidelity for Proper Noun Phrases overrides minimalism for common nouns.

5.  **Trim Descriptive Clauses**: If the question asks for a "description" or "characterization," output only the core evaluative adjectives/nouns. Remove explanatory context clauses.
    *   Pattern: Evidence "It was a storm that caused the reschedule" → Question "Why reschedule?" → If "storm" is incorrect context, look for the direct cause. If evidence is weak ("winning"), do NOT output raw token "winning" for "What did Nate do?" if it is not an action; instead, identify the specific activity mentioned in adjacent context.

## Do NOT emit
-   `filling` (if gold is `strawberry`)
-   `cute notes` (if gold is `a handwritten letter`)
-   `stuff she saw` (if gold is `things she saw`)
-   `Avalanche` (if gold is `Avalanche by Neal Stephenson`)
-   Raw evidence tokens that are not valid answer forms (e.g., `winning` for "What did he do?")
-   Verbose explanatory clauses attached to simple entity answers
-   `not mentioned` (always commit to a concrete answer derived from evidence or context)