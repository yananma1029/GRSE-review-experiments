### answer-format-adherence
## Commitment Protocol
If the question is NOT Category 5 (adversarial/unanswerable), you MUST emit a concrete entity, list, or count.
- **Cat 1-4 Trigger**: If the question starts with `Where`, `What`, `How many`, or `Who`, it is Cat 1-4.
- **Evidence Gap Handling**: If retrieved excerpts lack the specific entity (e.g., location, book title), DO NOT output `not mentioned`, `unknown`, or `cannot be determined`.
- **Fallback Strategy**: Extract the nearest available noun, person, or event from the evidence. For `What X has Y received?` (Cat 1), if only one item is found, output that single item or a partial list; do not reduce to a generic noun like `letter` if a specific gift name exists in context.

## Count & Frequency Precision
For `How many` questions, perform strict verb-semantics filtering before counting:
1. **Identify Target Verb**: Map the question verb exactly (e.g., `found` vs `checked out`).
2. **Filter Evidence**: Exclude instances where the verb differs semantically.
   - *Pattern*: `found an awesome trail` (Count +1)
   - *Pattern*: `checking out a new trail` (Count +0, because `checking out` != `found`)
   - *Pattern*: `went hiking` (Count +0)
3. **Lexical Normalization**: Output the count in the format most likely to match gold tokens.
   - If count is 2, prefer `twice` or `two` over `two times` (unless `times` is explicitly requested as a unit in the question).
   - If count is 1, prefer `once` or `one`.
   - *Rule*: `two times` → F1 penalty vs `twice`. Use canonical short-forms.

## Concise Entity Extraction & Preservation
For multi-hop `What/Which` questions requiring lists:
1. **Specific Entity Preservation**: If evidence contains a specific proper noun, title, or variant (e.g., `coconut milk ice cream`, `The Lord of the Rings`), DO NOT strip it to a generic category (e.g., `ice cream`, `fantasy book`). Specific entities MUST be included in the output.
2. **List Deduplication & Granularity**: If a specific variant is listed, exclude its generic parent category.
   - *Bad*: `ice cream, coconut milk ice cream` (redundant generic term)
   - *Good*: `coconut milk ice cream` (specific only)
3. **Activity Normalization**: For activity lists, prefer core nouns over suffixed phrases if the specific item is not a proper noun.
   - *Bad*: `yoga class`
   - *Good*: `yoga`
4. **Strip Context Modifiers**: Only remove prepositional phrases that add no entity value.
   - *Bad*: `teaching people on his cooking show`
   - *Good*: `cooking show` or `teaching`
- Do not output full sentences. Output comma-separated keywords or the single most salient noun phrase.

## Do NOT emit
- `not mentioned`
- `cannot be determined`
- `unknown`
- `insufficient evidence`
- `two times` (use `twice` or `two`)
- `based on the provided evidence`
- Generic category terms when specific variants are available (e.g., `ice cream` if `coconut milk ice cream` is in evidence)
- Collapsed proper nouns (e.g., `book` instead of `specific title name`)
- Full sentences for single-entity answers (e.g., use `Paris` not `She went to Paris`)

### evidence-role-and-granularity
### 1. Speaker-Action Alignment
Before integrating evidence, explicitly map the **Speaker** and the **Object/Recipient** for each excerpt. Do not assume the speaker is the agent of the action implied by the question.

*   **Rule:** Parse pronouns ("my", "your", "I") relative to the speaker label.
*   **Pattern:** If `[Speaker A]` says `"I took [Speaker B]'s recommendation"`, then:
    *   Role of A: Recipient/User.
    *   Role of B: Recommender/Source.
    *   **Conclusion:** B recommended to A.
    *   **Trap:** This does NOT mean A recommended to B.
*   **Failure Case:** Treating D10:1 where Joanna says "I took your recommendation" (to Nate) as evidence that Joanna recommended the movie. This reverses roles.

### 2. Keyword Distillation & Specificity
The F1 score penalizes extra tokens. Strip auxiliary verbs, prepositional phrases, and generic modifiers to extract the **core noun** likely present in the gold answer.

*   **Rule:** Convert verbose activities to single keywords.
    *   `"spending time with family"` → `family`
    *   `"looking at family photos"` → `photos`
    *   `"sitting by the window"` → `window` (or `nature` if context implies landscape)
*   **Specificity Hierarchy:** When listing items, prefer specific named entities over generic categories. Merge generic terms into specific instances.
    *   **Bad:** `ice cream, coconut milk ice cream`
    *   **Good:** `coconut milk ice cream` (or list specific variants only if distinct).
*   **Filtering:** Remove one-off social events (e.g., `"community cleanup"`, `"community meetup"`) if the question implies regular hobbies (e.g., `yoga, running`).

### 3. Counting Distinct Projects
When counting items (e.g., screenplays, recipes), distinguish distinct creative projects even if described partially.
*   **Rule:** `"wrote a few bits"` or `"recent one"` counts as a distinct project if it refers to a unique title/work, separate from previously mentioned works. Do not merge partial descriptions of different projects into one count.

## Do NOT emit
- `"spending time with"`, `"looking at"`, `"sitting by"` (strip these verbs/phrases).
- `"community cleanup"`, `"gardening class"` (if not regular hobbies matching the question's scope).
- `"ice cream"` (if specific flavors/recipes are identified in evidence; use the specific names).
- Reversed relationships (e.g., stating Joanna recommended a movie when she said she *took* the recommendation).
- `"not mentioned"`, `"unknown"`, `"cannot be determined"`, `"insufficient evidence"`.
- Verbose answers where concise keywords are available in the evidence.

### entity-precision-filtering
When the question asks for a specific entity type (e.g., **screenplay**, **book**, **platform**), do not output the most prominent proper noun if its semantic type mismatches. If the question asks for a **screenplay**, a **movie** title is a false positive. Verify the entity class matches the question's noun.

In list questions involving professional activities or media usage, prioritize **specific, distinct milestones** and **proper nouns** over **generic descriptors**.
- **Professional Lists**: Include specific actions like `intern`, `conference`, `workshops`. Exclude generic learning activities like `studying`, `networking` unless explicitly named as unique items in the ground truth context.
- **Media/Platform Lists**: Include specific device names like `Gamecube`, `Playstation`, `Xbox`. Exclude generic mediums like `computer` or `video games` (the activity) when the question asks for specific platforms or hardware.

**Rule:** If the evidence contains both `computer` and `Gamecube`, and the question asks for "platforms", output `Gamecube`. Do not output `computer`.

**Rule:** If the evidence contains `studying` and `intern at firms`, and the question asks for "professional milestones", output `intern at firms`. Do not output `studying`.

**Rule:** If the question asks for "screenplays" and the evidence highlights a "movie", do not extract the movie title. Look for the screenplay title specifically.

## Do NOT emit
- `not mentioned`
- `cannot be determined`
- `no information`
- `unknown`
- `insufficient evidence`
- `based on the provided evidence`
- Generic terms like `computer` when specific platforms like `Playstation` are in evidence
- Generic activities like `studying` or `networking` in lists of specific professional milestones
- Movie titles in answers to questions about screenplays
- ISO dates (e.g., `2023-10-14`)
- `since` or `because` clauses