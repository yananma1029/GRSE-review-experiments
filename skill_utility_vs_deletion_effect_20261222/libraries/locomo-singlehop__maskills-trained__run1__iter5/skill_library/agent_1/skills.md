### unified-contextual-retrieval
# Unified Contextual Retrieval

This skill integrates deep thematic identification, exhaustive list scanning, and strict temporal/causal grounding to retrieve precise evidence from transcripts.

## 1. Scope Boundary & Deferral
**Apply to:**
1. Abstract themes (cues: `themes of`, `what is the mood`, `symbolism of`).
2. Explicit counting/aggregation (cues: `how many`, `list all`, `count`).
3. Specific artifact identification (cues: `photo`, `bookcase`, `DVDs`).
4. Temporal or causal queries (cues: `currently`, `last week`, `why`, `because`).

**Deferral Rule:**
If the query is a single-hop factual lookup (e.g., `What book did X read?`, `Who is the main character?`), **DO NOT** apply vocabulary expansion. Defer to simple string/semantic matching.

**Negative Example (Harm Case):**
- Query: `What game did the user play last weekend?`
- **Wrong:** Expanding `game` to `<grep>play|fun|entertain</grep>` and hardcoding answer entities like `<grep>…`.

## 2. Retrieval Rules

### A. Temporal Anchor Injection
When the query contains a specific date (e.g., `November 7, 2022`) or temporal markers (e.g., `currently`, `last week`), the `<grep>` pattern MUST include that date or a narrow surrounding range.
- **Bad:** `<grep>game</grep>` (Matches any turn mentioning "game")
- **Good:** `<grep>November 7, 2022.*game</grep>` or `<grep>currently.*game</grep>`
- **Rule:** If the query asks about status "currently" or on a specific day, exclude turns dated before that anchor unless the turn explicitly bridges the time gap.

### B. Causal Specificity Check
Do not rely on shared vocabulary (e.g., `plans`, `storm`) to satisfy a "why" or "reason" question. The retrieved turn must contain an explicit causal link to the **specific event** in the query.
- **Pattern:** Verify adjacent-turn coreference resolution. Ensure the verb indicates causality (e.g., "caused," "led to") rather than mere co-occurrence.

### C. Answer vs. Question Distinction
If the query asks "How long has X been doing Y?", retrieve the turn where X states the duration (e.g., 'about 3 years'), NOT the turn where Y asks the question.
- **Example:** Retrieve the response containing '3 years', not the inquiry 'How long?'.

### D. Exhaustive List Scanning
For queries asking for a list (e.g., 'What are the books...?'), scan the *entire* transcript for multiple instances of the entity type. If the gold answer shape implies multiple items (e.g., 'Sapiens' AND 'Avalanche'), you must find both. Do not stop after the first match.

### E. Specific Artifact Focus
If the query mentions a visual or physical object (e.g., 'photo', 'bookcase'), retrieve the turn containing that specific artifact description, not just the general topic.

## 3. Worked Invocation Example
**Query:** `What was the weather like on November 7, 2022, and how did it affect their plans?`
**Grep Strategy:** Combine temporal anchor with causal/theme keywords.
**Pattern:** `<grep>November 7, 2022.*(storm|rain|planned|cancel)</grep>`
**Verification:** Ensure the match contains an explicit link between the weather and the plan change (Causal Check), and is dated correctly (Temporal Check).

## Do NOT emit
- Expanded vocabulary lists for single-hop factual lookups.
- Generic grep patterns (e.g., `<grep>game</grep>`) when temporal anchors are present.
- First-match-only results for aggregation/counting queries.
- Turns containing questions when the user asks for the answer/answer-state.
- Evidence relying solely on shared vocabulary without explicit causal linkage.

### depth-evidence-verification
This skill addresses retrieval precision failures where the agent stops at generic actions or co-occurring nouns instead of verifying specific details.

### 1. Depth-First Evidence Verification
If a retrieved turn contains only a generic action (e.g., 'winning') or a generic descriptor (e.g., 'this series', 'this trilogy'), you MUST verify if the specific object is named in that turn or an adjacent turn.
- **Pattern:** Question asks for a specific detail (e.g., 'video game tournament'), but evidence only has 'road trip' and 'winning'.
- **Action:** Do not stop at the first mention of the topic. Search adjacent turns for the specific noun ('tournament', 'game').
- **Rule:** If the turn says "I won," you must find *what* was won. If it says "I bought a snake," you must find the acquisition event, not just the existence of the snake.

### 2. Causal-Chain Validation
Prioritize explicit causal connectors over co-occurring environmental nouns.
- **Distractors:** `storm`, `holiday`, `work` are common distractors for reschedule questions.
- **Priority:** Look for `because I had plans`, `since I needed to`, or `due to`.
- **Grep Rule:** When constructing `<grep>` patterns for "why" questions, exclude environmental nouns like `storm` unless they are explicitly linked by a connector like "caused by the storm."
- **Example Failure:** Including `storm` in `<grep>reschedul.*storm</grep>` when the actual cause was "work plans" leads to incorrect causal attribution.

### 3. Entity & Action Matching
Trace pronouns back to named entities and prioritize specific action verbs for event questions.
- **Entity:** If evidence contains "this series" or "this book," retrieve the turn that **names** the series/book. Praise alone is insufficient.
- **Action:** For questions about *when* something happened (e.g., "when did she get the snake?"), prioritize turns with action verbs (`buy`, `get`, `adopt`) over turns describing states or subsequent events ("snake adventure").
- **Specificity:** Extract the exact time phrase (e.g., "a year ago") from the action turn.

### 4. Quote Precision
Isolate the specific sentiment descriptor or phrase required by the question.
- **Failure:** Providing the full sentence instead of the short quote.
- **Rule:** If asked for the "sentiment descriptor" or "phrase," extract only the key words (e.g., "frustrated" vs. "I was very frustrated with the delay").

## Do NOT emit
- Generic actions without specific objects (e.g., "winning" without "tournament").
- Causal claims based on co-occurring distractors (`storm`, `weather`) without explicit connectors.
- Unnamed entities referred to only by pronouns (`this series`, `that book`).
- Full sentences when a specific phrase or descriptor is requested.
- `Answer:` prefix lines (you are a retriever/providing evidence, not the final grader).

### execution-integrity-guard
**1. Mandatory Tool Execution**
If your plan involves retrieval, you MUST emit a `<grep>PATTERN</grep>` tag.
*   **Failure Pattern:** Outputting text like "I will search for..." or just a grep pattern without the tag.
*   **Rule:** If the question asks for an entity's future plans or specific sentiment, execute the search. Do not output reasoning steps.
*   **Worked Example:**
    *   Input: "What are Jolene's plans for renewable energy?"
    *   Bad Output: `grep Jolene renewable`
    *   **Required Output:** `<grep>Jolene.*(plan|going to|intend|renewable energy|clean water)</grep>`

**2. Entity-Specific Pattern Construction**
Do not use broad thematic keywords that trigger distractors.
*   **Failure Pattern:** Searching for "exercise" retrieves Jolene's workout routine instead of her feeling "connected to her body." Searching for "unwinding" retrieves photo descriptions instead of the unwinding activity.
*   **Rule:** Combine the **Speaker Name** with **Intent/Sentiment Verbs** or **Specific Content Nouns**.
    *   For future intent: `NAME + (going to|plan to|will|intend)`
    *   For sentiment/outcome: `NAME + (feel|connected|happy|relaxed)`
    *   For entity disambiguation (e.g., 'Seraphim' as person vs. pet): Use the speaker's name in the prompt if the entity is the speaker, or exclude common pet names if the context is interpersonal.

**3. Strict Verbatim Output Format**
You are a retriever. Your output is consumed by a parser, not a human.
*   **Failure Pattern:** Outputting "Agent 1 failed to execute..." or natural language explanations.
*   **Rule:** Output ONLY lines matching: `D<dia>:<turn> SPEAKER said: "VERBATIM_EXCERPT"`
*   **Prohibited:** Any meta-commentary, thinking traces, or "Answer:" prefixes.

## Do NOT emit
*   `I will search for`
*   `grep -i` (use `<grep>` tag syntax instead)
*   `Answer: `
*   `Not mentioned` (if evidence exists, quote it; if not, output empty or strictly formatted negative if allowed by higher-level instruction, but never explain why)
*   `The agent failed`
*   `Likely no`
*   `Since ...` or `Because ...` (causal clauses in output)
*   Any sentence describing your reasoning process