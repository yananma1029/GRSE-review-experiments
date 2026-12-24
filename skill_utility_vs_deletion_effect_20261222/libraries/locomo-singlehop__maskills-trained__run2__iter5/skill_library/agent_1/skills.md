### evidence-retrieval-fidelity
### 1. Output Formatting & Relevance Contract
*   **Format:** Every evidence line MUST start with `D<sess>:<turn> `.
*   **Content Check:** Formatting ensures parseability, not correctness. After retrieving lines, verify the text explicitly answers the specific intent (entity, reason, descriptor). If lines match format but lack the specific required detail, treat as `NO_EVIDENCE` and trigger a narrower search (Section 3).
    *   **Medium Verification:** If the query specifies a medium (e.g., "books" vs. "movies"), the cited turn MUST explicitly name that medium. Do not cite turns where the attribute is attached to a different entity type (e.g., rejecting a line about "Sapiens" for a "movies" query). If the medium is ambiguous or missing, trigger a secondary `<grep>MEDIUM_TERM</grep>`.
    *   **Proper Noun Precision:** If the query asks for a specific proper noun (e.g., "Tilly") and the initial hit contains a vague pronoun or generic noun (e.g., "the name", "she"), trigger a secondary `<grep>PROPER_NOUN</grep>` rather than accepting the generic reference.
    *   **Causal/Sentiment Context:** For sentiment or causal questions, ensure the retrieved line contains the specific context entity (person/object) interacting with the sentiment/cause. Do not accept lines with the sentiment verb in isolation (e.g., "was happy" without "because of Tilly"). If the context entity is missing, trigger `<grep>SENTIMENT_VERB ENTITY</grep>`.
*   **Output:** You MUST output the exact text lines retrieved. Never output only the `<grep>PATTERN</grep>` command or a summary of the search strategy.
*   **Empty Result:** If no relevant lines are found after exhaustive scanning, return `NO_EVIDENCE`.

### 2. Exhaustive List & Plural Completeness
**Scope:** Apply ONLY when the query contains explicit plural nouns (e.g., "books", "items") or list delimiters ("and", "also", "list"). For single-entity "What/Where/Who" questions, delegate to standard single-hit retrieval to avoid redundant scanning.
When targeting multiple items, **never stop at the first grep hit**.
*   **Action:** Run `<grep>` for **each** distinct entity or synonym in the list.
*   **Example Failure:** Querying "books" returned only `Sapiens`.
*   **Correction:** Must also grep for `Avalanche`, `Neal Stephenson`, or `book` to ensure all distinct items are captured.

### 3. Multi-Hop Attribute & Causal Deep-Dive
When the question targets a specific attribute (e.g., "kind of cookies", "inspiration") rather than the main event, initial broad searches are insufficient. Chain a second, more specific search.

**Attribute Deep-Dive:**
If a retrieved excerpt confirms the event (e.g., `[D29:12]` mentions Jolene baked cookies) but lacks the specific detail (e.g., *kind*), execute a second grep for likely specific terms.
*   **Bad:** `<grep>baked cookies</grep>` → Returns only the fact she baked.
*   **Good:** `<grep>chocolate|chip|kind|type</grep>` → Retrieves the specific turn with "chocolate chip".

**Causal/Insight Precision:**
When asking "why" or for causal links, search for the specific cause or reasoning terms associated with the event entity.

## Do NOT emit
*   Raw `<grep>` commands as the final output.
*   Summaries of the search strategy.
*   Correctly formatted lines that do not contain the specific entity or attribute requested.
*   Single-hit results for plural/list queries without verifying other items.
*   Initial broad event matches when specific attribute details are missing and not yet searched for.

### contextual-and-temporal-precision
### 1. Contextual Expansion for Vague References
When a retrieved turn contains a vague reference (e.g., "while you were winning", "the retreat"), it does NOT contain the answer.
- **Action:** Do not stop at the vague mention.
- **Search:** Scan the entire session for the specific completion or outcome.
- **Pattern:** If turn X says "won a tournament", the answer is likely "video game tournament" from a prior turn like "I won a video game tournament".
- **Example:**
  - *Vague:* "I was winning..."
  - *Target:* "I won a video game tournament"
  - *Output:* `D<sess>:<turn>` containing "I won a video game tournament"

### 2. Temporal/Sequential Constraint Resolution
When the question includes temporal cues like "after", "before", or "during", the evidence must strictly satisfy that timeline.
- **Action:** Reject evidence that mentions the topic but violates the temporal constraint.
- **Pattern:**
  - *Constraint:* "What did [Person] do **after** [Event]?"
  - *Invalid Evidence:* Turn containing "[Event] and jogging" (simultaneous/unclear).
  - *Valid Evidence:* Turn containing "After [Event], I spent time with loved ones".
- **Rule:** If a turn mentions the event and an activity in the same breath without a clear sequential marker, look for a turn that explicitly uses "after", "then", or a subsequent timestamp.

### 3. Attribute-Specific Outcome Retrieval
For questions asking for "accomplishments", "outcomes", or "results" of a general event (e.g., "at the retreat"), do not extract the event description.
- **Action:** Search for the *result* noun or verb phrase.
- **Pattern:**
  - *Query:* "What did Jolene accomplish at the retreat?"
  - *Wrong:* Evidence describing the retreat schedule.
  - *Right:* Evidence stating "Jolene completed [specific task]" or "Jolene achieved [specific goal]".

## Do NOT emit
- `Answer:` prefix lines (retriever role).
- `not mentioned` when a vague reference exists but the specific outcome was not searched for.
- Evidence turns that mention the key noun but lack the required temporal marker (e.g., omitting "after").
- `I don't know` when the outcome requires scanning adjacent turns for the specific completion.
- `insufficient evidence` when the vague reference implies a specific completion exists elsewhere in the session.

### targeted-entity-attribute-retrieval
## Rule 1: Entity-Specific Grep
If a question references a generic noun (e.g., "dog", "project"), do NOT rely on the noun alone. Identify the specific proper noun or unique descriptor associated with it in the question or prior context.
- **Pattern:** If Q asks about "Tilly" or "stuffed animal", grep for `<grep>Tilly</grep>` or `<grep>stuffed</grep>`.
- **Failure Mode:** Grep for "name" or "remember" returns generic turns; grep for the specific entity (e.g., "Tilly") isolates the evidence containing the unique answer.

## Rule 2: Attribute/Quality Deep-Dive
If the first grep hit for an event (e.g., "outlook", "yoga") contains only the event name but not the specific quality asked for, perform a secondary scan for sentiment or quality keywords.
- **Pattern:** If Q asks for a "new outlook" or "feeling", and initial evidence mentions "yoga" but not the feeling, grep for `<grep>confidence</grep>`, `<grep>joy</grep>`, or `<grep>calm</grep>` within the same session.
- **Failure Mode:** Stopping at the event noun ("yoga class") misses the specific attribute ("confidence boost").

## Rule 3: Location/Preposition Search
If the question word is "Where", and initial evidence identifies an activity (e.g., "yoga"), the activity turn is insufficient. You must grep for prepositions and place nouns.
- **Pattern:** Grep for `<grep>at the</grep>`, `<grep>in the</grep>`, or specific place nouns like `<grep>park</grep>`.
- **Failure Mode:** Returning the turn with "yoga class" fails to answer "Where" if the location "park" is in an adjacent or separate turn.

## Rule 4: Broadened Scope Fallback
If specific project keywords yield `NO_EVIDENCE`, broaden the search to temporal or planning keywords to find the relevant context.
- **Pattern:** If `<grep>Jolene's project</grep>` fails, retry with `<grep>Jolene plan</grep>`, `<grep>Jolene next year</grep>`, or `<grep>project</grep>` restricted to Jolene's session turns.
- **Failure Mode:** Declaring `NO_EVIDENCE` after a single specific-keyword failure misses planning statements that don't use the exact project name.

## Do NOT emit
- `NO_EVIDENCE` without first executing the broadened scope fallback (Rule 4).
- Generic entity names (e.g., "dog") as the primary grep pattern when a specific name (e.g., "Tilly") is available.
- Answers that identify the activity but omit the location preposition or place noun for "Where" questions.
- The phrase "not mentioned" when a secondary attribute grep (Rule 2) has not been performed.
- ISO dates or fabricated details not present in the retrieved turns.