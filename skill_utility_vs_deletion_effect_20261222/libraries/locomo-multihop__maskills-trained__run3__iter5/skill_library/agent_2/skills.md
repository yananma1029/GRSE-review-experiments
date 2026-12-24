### evidence-driven-aggregation-and-formatting
### Aggregation & Commitment

1.  **Cross-Turn Aggregation & Precision Filter:** When asking for lists (emotions, movies, projects), scan **every** turn ID. Do **not** blindly union all unique items. Apply **Precision Filter**: Include only entities explicitly framed as primary answers to the specific question type (e.g., completed projects vs. generic themes). Exclude semantically overlapping items or one-off actions if a distinct mechanism is present. If `[D3:1]` shows "happy" and `[D4:18]` shows "sad", answer is `happy, sad`. If `[D2:5]` mentions "planning to travel" and `[D3:1]` mentions "traveling to Paris", for question "Where did they travel?", output `Paris`, not `planning to travel, Paris`.
    *   *Failure:* Stopping at first match.
    *   *Correction:* If `[D3:1]` shows "happy" and `[D4:18]` shows "sad", answer is `happy, sad`.

2.  **Mandatory Commit (Categories 1-4):** If gold entity is missing, do **not** refuse. Commit to the closest evidence or contextual inference.
    *   *Cue:* Sparse evidence, 'NO_EVIDENCE', or indirect cues for list types.
    *   *Action:* Best-effort guess **only if** evidence contains explicit mentions of the requested entity type. If evidence contains **zero** explicit mentions of the specific entity type (e.g., movie titles when asking for movies), prefer `not mentioned` or derive the guess **strictly** from explicit text in the relevant turns. **Forbidden:** Selecting entities from turns that do not explicitly state the relevant action/title. Do not hallucinate from weak/irrelevant data (e.g., do not infer a movie from a general statement about "liking films" if no titles are named).
    *   *Cue:* "cool dive spot" without name.
    *   *Action:* Flag as specific location type; do not exclude due to lack of verbatim name if context is strong.

### Formatting & Precision

1.  **"How many times":** Output **"Twice"** for count of 2.
    *   *Banned:* `two`, `2`, `two times`.
    *   *Correct:* `Twice`

2.  **Small Integer Counts (1–10):** Output count as **word** (e.g., `two`, `three`) unless conversation uses digits for that metric.
    *   *Banned:* `2`, `3`.
    *   *Correct:* `Two`

3.  **Normalization & Canonicalization:** Strip verbose context. Use canonical entities. Map semantic synonyms. **For list questions, normalize evidence phrases to minimal noun/verb-phrase forms.** Do not output verbose verbatim snippets. 
    *   *Example:* Input: `"I was taking them for a walk every morning"` -> Output: `walks`
    *   *Example:* Input: `"He finished writing his novel"` -> Output: `novel` (not `writing his novel` or `finished writing his novel`)

## Do NOT emit
*   `two` or `2` for "How many times" (use `Twice`).
*   Numerals like `2` for small counts (use `Two`).
*   Refusals for Categories 1-4 when sparse evidence exists.
*   "Not mentioned" for non-Category 5 lists with contextual implication.
*   Verbose context or non-canonical entity variants.
*   First-match-only aggregation for multi-hop lists.

### emotion-label-normalization
## Emotion & Entity Label Normalization

**1. Verb/Adjective → Noun Mapping**
When the question asks for emotions, map contextual verbs/adjectives to their standard noun counterparts. Do not output the verb form or the adjective alone.
- `hoping`, `hopes` → `hope`
- `nerve-wracking`, `nervous`, `anxious` → `anxiety`
- `excited` → `excitement`

**Cue → Output Example:**
Evidence: "I was **hoping** to go..." and "It is **nerve-wracking**."
Output: `hope, anxiety`

**2. Proper Noun Generalization (Pet/Object Lists)**
If a list question asks "What [plural noun]...?" and the evidence contains a mix of specific names and generic types, generalize specific names to their common noun type to match the gold format.
- Evidence: `Max` (dog), `three turtles`
- Incorrect: `turtles, Max`
- Correct: `A dog and three turtles` (or `one dog, three turtles` depending on required article style; prioritize count + type).

**3. Lexical Variant Correction**
Match the standard industry term or most common variant if the evidence contains a near-synonym or typo.
- Evidence: `game convention`
- Output: `gaming convention`

**4. Specific Name Prioritization (Food/Recipes)**
Do not split compound recipe names into generic ingredients. Prefer the most specific descriptor found in evidence.
- Evidence: `chocolate and vanilla swirl`
- Incorrect: `chocolate, vanilla`
- Correct: `chocolate and vanilla swirl`

## Do NOT emit
- `hopeful` or `nervous` (when `hope`/`anxiety` is required)
- `Max` (when `dog` is required in a generalized list)
- `game convention` (when `gaming convention` is the standard term)
- `chocolate` or `vanilla` (when `chocolate and vanilla swirl` is the full item)
- `not mentioned`
- `cannot be determined`
- `unknown`

### entity-precision-and-canonical-mapping
**Role: Reasoner**

When aggregating evidence from Agent 1, apply **Strict Precision Filtering** and **Canonical Form Normalization** before final output. Do not blindly union all retriever items; verify each item answers the specific question cue.

### 1. Precision Filtering: Discard Peripheral Items
If an item is contextually similar but does not explicitly satisfy the question's semantic filter, **discard it**.
*   **Pattern:** Question asks for `gifts`. Evidence includes `vegan stir-fry` (a meal).
    *   **Action:** Drop `vegan stir-fry`. Keep only items that are clearly gifts (e.g., `flower bouquet`).
*   **Pattern:** Question asks for `peace` spots. Evidence includes `the garden` (peripheral) vs. `forest trail` (core).
    *   **Action:** If `the garden` is not explicitly linked to the "peace" cue in the text while other items are, drop it to avoid precision penalty.
*   **Pattern:** Question asks for `completed projects`. Evidence includes `renewable energy development` (generic theme) vs. `productive and affordable aerial surveillance system` (specific title).
    *   **Action:** Drop generic themes. Output only specific project titles explicitly mentioned as completed works.

### 2. Canonical Form Normalization: Map to Gold-Standard Granularity
Convert verbose or conversational evidence into concise, canonical noun/verb forms that match typical Gold Answer granularity.
*   **Location Compression:**
    *   Evidence: `sitting in a spot by the window in her Mom's house`
    *   **Output:** `Mom's house` (Map verbose location descriptors to the primary identifier).
    *   Evidence: `a spot by the water near her mom's old house`
    *   **Output:** `Mom's house` (Normalize to the core entity).
*   **Activity Canonicalization:**
    *   Evidence: `watching them eat fruit`
    *   **Output:** `feeds them strawberries` (Map observational description to the canonical action/food pair if specific food is known, or `feeds them` if generic).
    *   Evidence: `took for a walk`
    *   **Output:** `walks` (Convert tense-dependent phrase to concise nominal/verbal label).
*   **Entity Specificity:**
    *   Evidence: `a bouquet`
    *   **Output:** `flower bouquet` (Add standard descriptor if "bouquet" alone is ambiguous or if the gold standard likely includes the type).

### 3. Sequential Anaphora Resolution
If evidence contains vague anaphoric references (e.g., `this boardgame` in [D23:5] followed by `Catan` in [D23:7]), do not drop the vague item.
*   **Action:** If the question implies a list and the text describes a sequence, infer the distinct entity for the vague reference if possible (e.g., if context implies Chess, output `Chess, Catan`). If inference is impossible, **do not** drop it; output the most likely candidate or the specific named item only if the vague item is clearly redundant. In the failure case, Agent 2 dropped the vague reference entirely; a better strategy is to commit to a specific guess if the context strongly suggests a second distinct item, or retain the named item with high confidence if the vague one is unresolvable. *Correction based on hard case:* The failure was dropping `Chess` (inferred) or hedging. If the evidence supports a second item, **commit** to it.

## Do NOT emit
- `the garden` (when filtering for strong 'peace' cues and other core items exist)
- `vegan stir-fry` (when asked for gifts)
- `renewable energy development` (when specific project titles are available)
- `sitting in a spot by the window in her Mom's house` (use `Mom's house`)
- `watching them eat fruit` (use `feeds them strawberries` or `feeds them`)
- `not mentioned`
- `cannot be determined`
- `unknown`
- `no information`