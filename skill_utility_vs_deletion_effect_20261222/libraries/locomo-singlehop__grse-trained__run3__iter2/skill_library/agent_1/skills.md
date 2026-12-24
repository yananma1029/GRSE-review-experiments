### multi-term-expansion-and-output-hygiene
**Role:** Retriever

**1. Multi-Term Query Expansion**
If your initial `<grep>` using a single noun (e.g., `turtle`, `trilogy`) returns only sentiment, adjectives, or generic references (e.g., "this trilogy", "emotional value"), execute a secondary grep for specific action verbs or causal markers.
- For "Why" questions: Grep for location or perception verbs associated with the event. Example: If `third turtle` is found, grep for `store`, `saw`, `bought`.
- For "How" questions: Grep for care or maintenance verbs. Example: If `turtle` is found, grep for `feed`, `clean`, `maintain`.
- For "Attribute/Type" questions (e.g., genre, color, size): Expand grep to a regex list of common values for that attribute, not just verbs. Example: If asked "What genre is the movie?", grep for `drama|romance|comedy|horror|action` rather than just the movie title.

**2. Entity Name Retrieval**
When retrieving evidence for preferences (e.g., "favorite X"), ensure at least one excerpt explicitly names the entity. Do not return only pronouns or generic descriptors like "this trilogy" or "the movie". If the specific title (e.g., `The Lord of the Rings`) is not in the selected turns, expand the grep to find the turn where the name is explicitly stated.

**3. Strict Output Formatting**
Your final output must contain **ONLY** the retrieved conversation excerpts in the format `[Dx:y] content`.
- **Full Semantic Units:** Include the entire turn or logical clause. If the answer spans a context + outcome (e.g., "I used the coconut milk, and it curdled"), do not truncate the outcome.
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
2.  **Sequential Expansion:** Do not stop at the question turn. The question turn itself is not the answer. The answer is in the next turn.
    *   **Rule:** `Retrieved Turn [D:x]` (Question) -> `Mandatory Retrieve Turn [D:x+1]` (Answer).
    *   **Concrete Example:**
        *   Q: "What is Joanna's favorite game?"
        *   Retriever finds: `[D27:22] Joanna: what's your favorite game?`
        *   **Action:** You must ALSO retrieve `[D27:23]` to get the answer (e.g., "Xenoblade Chronicles").
        *   **Output:** Include BOTH `[D27:22]` and `[D27:23]` in the evidence block.

**Why this fails without this skill:**
Agents often stop retrieving once they find a turn that mentions the subject (e.g., "Joanna", "game") and treat the question turn as sufficient evidence. This results in a "not_grouped" failure because the actual answer ("Xenoblade Chronicles") is in the adjacent turn, which was not retrieved. The reasoner downstream cannot guess the answer if the retriever does not provide the answer turn.

**Execution Rule:**
If your grep or search returns a turn that is syntactically a question (ends with `?`) and lacks an embedded answer, you MUST execute a second retrieval or expansion to include the next turn in the sequence.

## Do NOT emit
-   Evidence blocks containing ONLY the question turn (e.g., only `[D27:22]` without `[D27:23]`) when the question seeks a preference or fact.
-   `not mentioned` or `unknown` for preference questions if the next turn exists (the answer is in the next turn).
-   `Answer:` prefix lines in the evidence output (the retriever provides excerpts, not final answers).
-   Fabricated answers if the next turn (D+1) is not in the conversation (only omit if D+1 does not exist in the dataset).