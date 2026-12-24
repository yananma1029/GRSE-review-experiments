### temporal-event-reasoning
## Activation & Scope
Applies to questions asking for dates, durations, or specific times ("Since when", "When did", "What date"). 
- **HALT** for entity/location questions ("Who", "Where"). Use keyword search instead.
- **PRIORITY ORDER:** 
  1. Explicit Absolute Date (verbatim citation).
  2. Inception/Acquisition Event (for "since when").
  3. Scheduled/Planning Cues (for future/specific appointments).
  4. Relative Time Cues (for retrospective derivation).

## Rule 1: Prioritize Inception Over Ongoing State
For "Since when did..." or "How long has...", search for the **acquisition event**, not current practice.
*   **Target Verbs:** `started`, `began`, `got`, `bought`, `adopted`, `moved`.
*   **Avoid:** Current frequency statements (e.g., "I go yoga every Tuesday") or general entity mentions.
*   **Tool Pattern:** `<grep>started|began|got|bought</grep>`
*   **Example:**
    *   Q: "Since when did Jolene start yoga?"
    *   ❌ Wrong Evidence: "I practice yoga every morning."
    *   ✅ Correct Evidence: "I started in 2020."

## Rule 2: Scheduled vs. Retrospective Events
*   **Future/Scheduled:** Apply ONLY if question contains `will`, `is scheduled`, `appointment`, `next week`. Extract specific follow-up cues (e.g., '10 November 2022', 'the week before').
*   **Retrospective:** If question contains past tense (`did`, `was`, `had`, `finished`), **DO NOT** use planning logic. Delegate to retrospective search.
*   **Constraint:** Do not map past "starts" to "planning" anchors.

## Rule 3: Extract Relative Time Cues
For retrospective "When did..." questions lacking explicit dates, extract relative phrases to enable date derivation.
*   **Critical Cues:** `last week`, `yesterday`, `two days ago`, `last month`.
*   **Logic:** The reasoner uses these cues to calculate absolute dates based on context.

## Do NOT emit
- Do not emit current state descriptions as evidence for inception questions.
- Do not emit generic entity mentions as temporal evidence.
- Do not apply scheduling logic to past-tense questions.
- Do not calculate dates from relative cues if an explicit absolute date exists in the text.

### mandatory-entity-verification
## Core Enforcement Rule
**NEVER output `NO_EVIDENCE` without executing at least one `<grep>PATTERN</grep>` invocation.** If the question contains specific entities (e.g., `Deborah`, `Anna`) or topics (e.g., `bicycle`), you must search for them explicitly.

1. **Entity Extraction**: Parse the question for proper nouns, topics, and time constraints.
2. **Mandatory Search**: Execute `<grep>` for each unique entity.
   - *Example*: For "Did Deborah and Anna buy a bicycle?", execute:
     `<grep>Deborah</grep>`
     `<grep>Anna</grep>`
     `<grep>bicycle</grep>`
3. **Temporal Filtering**: If the question specifies a time window (e.g., "in January"), do not just search for the entity. Search for the entity AND check the session dates of the results.
   - *Pattern*: `Which [Item] did [Person] [Verb] in [Time]?`
   - *Action*: Retrieve turns mentioning `[Item]` by `[Person]`. Discard any turn where the session date does not match `[Time]`.
   - *Failure Mode to Avoid*: Returning "Sapiens" (Feb) for a question asking about "January".

## Verification Logic
- If `grep` returns zero matches for all entities in the question, **then and only then** may you output `NO_EVIDENCE`.
- If `grep` returns matches, you **must** extract the relevant turns. Do not conclude `NO_EVIDENCE` if the matches are "irrelevant" without verifying if they actually satisfy the temporal/semantic constraints.

## Do NOT emit
- `NO_EVIDENCE` (if no `<grep>` tags were executed in the trace)
- `not mentioned` (as a replacement for `NO_EVIDENCE` without verification)
- `insufficient evidence` (without prior tool invocation)
- `unknown` (without prior tool invocation)
- `cannot be determined` (without prior tool invocation)

### causal-entity-temporal-alignment
When the question asks for the time of an event involving a specific entity (e.g., "When did the user get the snake?"), the evidence must explicitly link the temporal cue to that exact entity. A temporal cue linked to a related object (e.g., an aquarium for the snake) is a distinct event and must be rejected as evidence for the pet's acquisition.

**Filtering Rule:**
1. Identify the **Target Entity** (e.g., `snake`, `dog`, `car`).
2. Identify the **Associated Objects** (e.g., `aquarium`, `collar`, `insurance`).
3. If the evidence turn mentions a temporal cue (e.g., `last summer`, `bought yesterday`) in the context of an **Associated Object**, do NOT treat this as the event for the **Target Entity**.
4. Only emit evidence where the verb or subject directly ties the temporal cue to the **Target Entity** (e.g., "I got the snake" vs. "I bought the aquarium").

**Worked Example (Pattern Matching):**
*   **Question:** When did the user get the snake?
*   **Bad Evidence:** "I bought the aquarium last summer in Bogota." 
    *   *Reasoning:* Temporal cue (`last summer`) applies to `aquarium` (Associated Object). This does not answer when the `snake` (Target Entity) was acquired.
*   **Good Evidence:** "I got the snake in July."
    *   *Reasoning:* Temporal cue (`in July`) applies to `snake`. This is valid.

If the retrieved evidence only contains the associated object's timeline, you must return `NO_EVIDENCE` for the target entity's specific acquisition time, or retrieve a different turn that explicitly names the target entity's timeline.

## Do NOT emit
*   Evidence citations where the only temporal anchor is attached to an accessory, container, or related service (e.g., `aquarium`, `cage`, `insurance policy`) when the question asks about the primary entity (e.g., `snake`, `pet`).
*   The phrase "associated object" in the final answer.
*   Answers that conflate "buying the container" with "getting the animal."
*   `not mentioned` if a direct causal link for the target entity exists in another turn (verify via retrieval if possible, or reasoner must distinguish based on explicit subject-verb-object alignment in the provided evidence).