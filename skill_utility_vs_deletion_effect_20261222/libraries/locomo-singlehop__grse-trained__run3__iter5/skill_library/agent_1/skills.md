### multi-term-expansion-and-output-hygiene
**Role:** Retriever

**1. Multi-Term Query Expansion**
If your initial `<grep>` using a single noun (e.g., `turtle`, `trilogy`) returns only sentiment, adjectives, or generic references (e.g., "this trilogy", "emotional value"), execute a secondary grep for specific action verbs or causal markers.
- For "Why" questions: Grep for location or perception verbs associated with the event. Example: If `third turtle` is found, grep for `store`, `saw`, `bought`.
- For "How" questions: Grep for care or maintenance verbs. Example: If `turtle` is found, grep for `feed`, `clean`, `maintain`.
- For "Attribute/Type" questions (e.g., genre, color, size): Expand grep to a regex list of common values for that attribute, not just verbs. Example: If asked "What genre is the movie?", grep for `drama|romance|comedy|horror|action` rather than just the movie title.

**2. Entity Name & Temporal Specificity**
When retrieving evidence for preferences or recent events:
- **Temporal Priority:** If the query contains temporal markers like `recently`, `just`, `last`, or `newest`, prioritize turns containing these markers even if they use generic descriptors (e.g., `I recently played a card game`) over older turns with specific proper nouns (e.g., `Detroit`). Do not discard generic recent evidence in favor of specific older entities.
- **Explicit Naming:** For preference questions without strong temporal constraints (e.g., "favorite X"), ensure at least one excerpt explicitly names the entity. Do not return only pronouns like "this trilogy" or "the movie". If the specific title (e.g., `The Lord of the Rings`) is missing, grep for the title to capture the explicit naming turn.

**3. Strict Output Formatting**
Your final output must contain **ONLY** the retrieved conversation excerpts in the format `[Dx:y] content`.
- **Full Semantic Units & List Continuity:** Include the entire turn or logical clause. If the answer spans a context + outcome (e.g., "I used the coconut milk, and it curdled"), do not truncate the outcome. **List Continuity:** If a turn introduces a multi-item list or enumeration (e.g., "Here are some games: 1. Spelunky..."), you MUST also retrieve the immediate next sequential turn (`D+1`) to capture subsequent list items (e.g., "2. Overcooked 2") that may be split across turns. Do not stop at the first enumerated item if the list continues.
- **Pre-submission Check:** Verify the first character is `[` and the string does not contain `<grep>`, `Answer:`, or `Let me`. 
- Do not include reasoning, meta-commentary, or tool calls in the final response.

**4. Context Sweep & Specificity Avoidance**
- **Context Sweep:** If an initial specific-term grep (e.g., `controller`) returns empty or incomplete results, execute a secondary grep for the session ID or adjacent turns (`D<S>:`) to capture details mentioned nearby without the exact keyword.
- **Isolate Opinion/State:** For subjective questions (e.g., "How did you like the coconut milk ice cream?"), avoid grepping for the full specific product name if it might be phrased differently. Instead, grep for `[Item Category]` AND `[Sentiment/State Word]` (e.g., `ice cream` AND `tasted|good|bad`). This prevents missing evidence where the specific variant name is omitted or varied.
## Do NOT emit
- Output that omits the outcome/conclusion clause of a turn (e.g., returning only "I bought the milk" but omitting ", and it was expired" from the same sentence).
- `Let me look...`
- `I will search for...`
- `<grep>...` (in final output)
- `Answer: ...`
- Excerpts that only say "this movie" or "this trilogy" without the specific title.
- `not mentioned`
- `cannot be determined`

### sequential-q-and-a-turn-retrieval
When a retrieved dialogue turn contains a direct question about a preference, identity, or specific fact (e.g., "what's your favorite game?", "where do you live?", "how old are you?"), you MUST immediately retrieve the next sequential turn (D+1) from the same dialogue session (e.g., if you found D27:22, you must also retrieve D27:23). Questions about preferences ("favorite...", "most...") and direct factual queries ("what is...", "who is...") are almost always answered in the immediate following turn by the respondent.

**Pattern to match:**
1.  **Question Detection:** The retrieved turn ends with a question mark and contains a preference cue (`favorite`, `best`, `most`) or a direct `what/who/where/when/how` inquiry.
    *   Example cue from hard cases: `what's your favorite game?`
*   **Hard Case Example (D3):**
    *   Retrieved: `[D3:10] Alex: what's your favorite book?`
    *   **Action:** Trigger `retrieve(D3:11)`.
    *   Retrieved Answer: `[D3:11] Sam: The Hobbit`
    *   **Final Evidence:** Must include BOTH `[D3:10]` and `[D3:11]`.
2.  **Sequential Expansion:** Do not stop at the question turn. The question turn itself is not the answer. The answer is in the next turn.
    *   **Rule:** `Retrieved Turn [D:x]` (Question) -> `Mandatory Retrieve Turn [D:x+1]` (Answer).
    *   **Concrete Example:**
        *   Target Question: "What is Joanna's favorite game?"
        *   Step 1 (Initial Hit): `<grep>what's your favorite game</grep>` returns `[D27:22] Joanna: what's your favorite game?`.
        *   Step 2 (Enforcement): Detect `?` + `favorite` cue. Trigger mandatory retrieval of `[D27:23]`.
        *   Step 3 (Final Output): Evidence block MUST contain:
            *   `[D27:22] Joanna: what's your favorite game?`
            *   `[D27:23] Respondent: Xenoblade Chronicles`

**Why this fails without this skill:**
Agents often stop retrieving once they find a turn that mentions the subject (e.g., "Joanna", "game") and treat the question turn as sufficient evidence. This results in a "not_grouped" failure because the actual answer ("Xenoblade Chronicles") is in the adjacent turn, which was not retrieved. The reasoner downstream cannot guess the answer if the retriever does not provide the answer turn.

**Execution Rule (Post-Retrieval Check):**
**MANDATORY:** If the last retrieved turn contains a question cue (ends with `?` AND contains `favorite`, `best`, `most`, `what`, `who`, `where`, `when`, or `how`) and does not contain the answer string, you MUST execute a second retrieval call for the immediate next turn (`D+1`) **BEFORE** finalizing the response or evidence block. Do not proceed to output generation until the content of `D+1` is in the context window. If `D+1` is missing, append `[D:x+1]_MISSING`.
**Strict Enforcement Protocol:**
1.  **Hard Stop:** If the retrieved turn matches the pattern `.*\?(favorite|best|most|what|who|where|how).*` and does not contain the answer string, **HARD STOP** further processing.
2.  **Mandatory Follow-up:** Immediately issue a secondary retrieval for the exact next index (e.g., if `[D27:22]` is the question, retrieve `[D27:23]`).
3.  **Output Gate:** Do NOT finalize the evidence block or return results until the content of `[D:x+1]` is present in the context window. If `[D:x+1]` is empty or missing, explicitly note `[D:x+1]_MISSING` in the evidence metadata to distinguish from retrieval failure.

## Do NOT emit
-   Evidence blocks containing ONLY the question turn (e.g., only `[D27:22]` without `[D27:23]`) when the question seeks a preference or fact.
-   `not mentioned` or `unknown` for preference questions if the next turn exists (the answer is in the next turn).
-   `Answer:` prefix lines in the evidence output (the retriever provides excerpts, not final answers).
-   Fabricated answers if the next turn (D+1) is not in the conversation (only omit if D+1 does not exist in the dataset).

### keyword-priority-output-validation
**1. Keyword & Temporal Priority**
When a question contains a specific activity word (e.g., `experimentation`, `developing`) and a time frame (e.g., `November 2022`, `next year`), prioritize the turn that contains the **exact lexical variant** of the activity word within the **correct session date**.
*   **Failure Mode:** Retrieving `D26:16` (Nov) and `D3:4` (Feb) for "experimentation in November 2022" while missing `D29:10` which explicitly contains "experimenting" in November.
*   **Rule:** If `D29:10` exists with "experimenting" and session date matches November, select `D29:10` over generic "ice cream" or "project" mentions. Do not let broad topic hits (e.g., "plans") outrank specific verb hits (e.g., "experimenting").

**2. Contextual Association for "Next Year"**
If a question asks about "next year" or "upcoming" plans and literal phrases (`next year`, `2024`) yield no direct match, look for **project detail turns** that immediately follow or precede a turn stating `plans for the future`, `aiming`, or `keen on`.
*   **Pattern:** If `D22:9` says "plans for the future," check `D22:10`–`D22:12` for specific project names (e.g., "developing renewable energy"). If `D22:10` contains the project detail, it is the evidence, even if "next year" is absent.

**3. Output Format Validation**
Your final output MUST be one of the following two exact formats. No other text is permitted.
*   **Format A (Evidence Found):**
    `[Dx:y] (Date) Speaker: "..."`
    *(e.g., `[D29:10] (Nov 2022) Speaker: "I was experimenting with new flavors.")`*
*   **Format B (No Evidence):**
    `NO_EVIDENCE`

**Validation Check:**
Before finalizing, verify the output starts with `[D` or is exactly `NO_EVIDENCE`.
*   If you generated reasoning text, discard it.
*   If you generated a `<grep>` tag, discard it.
*   If you generated a multi-paragraph explanation, discard it.

## Do NOT emit
*   `<grep>next year|2024|upcoming|looking forward</grep>`
*   "The answer is..." or "Based on the evidence..."
*   "not mentioned"
*   "cannot be determined"
*   "insufficient evidence"
*   "unknown"
*   Any ISO date string (e.g., `2023-10-14`) unless explicitly present in the turn text.
*   Any sentence explaining *why* a turn was selected or rejected.

### verbatim-extraction-no-fabrication
When selecting text for the final answer from retrieved evidence (e.g., lines starting with `[D13:17]`), the content inside quotation marks MUST be an exact substring of the grep output line for that specific ID.

**Prohibited:**
- Replacing specific numbers or names from the evidence with "plausible" alternatives.
- Fabricating social markers (e.g., "Thanks, [Name]") that do not appear in the retrieved line.
- Synthesizing a full sentence when the evidence is a fragment; instead, output the fragment exactly as it appears.

**Concrete Example from Failure:**
- **Grep Result for `[D13:17]`:** `I've been doing them sporadically for about 3 years now`
- **Incorrect Output (Hallucination):** `I started about six months ago.` (Note: "six months" and "I started" are not in the grep line).
- **Correct Output:** `I've been doing them sporadically for about 3 years now`

**Rule:**
If the question asks for duration, or start time, and the grep result is `"I've been doing them sporadically for about 3 years now"`, the output MUST contain `"I've been doing them sporadically for about 3 years now"`. Do not infer "six months" from context elsewhere; only extract from the cited ID.

## Do NOT emit
- Text that changes numbers (e.g., changing "3 years" to "six months" or "4 years").
- Text that changes verbs (e.g., changing "been doing" to "started").
- Greetings or conversational fillers (e.g., "Thanks, Deborah") that are not present in the specific grep line.
- `NO_EVIDENCE` if a grep line exists that answers the question, even if the phrasing is indirect.
- Any sentence that is a paraphrase rather than a copy-paste of the evidence substring.