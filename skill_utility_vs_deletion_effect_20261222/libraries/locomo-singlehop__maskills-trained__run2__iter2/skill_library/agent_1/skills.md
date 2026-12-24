### multi-hop-evidence-deep-dive
## Cascading Search Strategy

When the question targets a specific attribute (e.g., "kind of cookies", "inspiration") rather than the main event, your initial search for the event keyword (e.g., `cookies`, `party`) is insufficient. You must chain a second, more specific search for the attribute or the causal link.

**1. Attribute Deep-Dive**
If a retrieved excerpt confirms the event (e.g., `[D29:12]` mentions Jolene baked cookies) but lacks the specific detail requested (e.g., *kind*), do not stop. Execute a second grep for likely specific terms or the attribute itself.
*   **Bad:** `grep "baked cookies"` → Returns only the fact she baked.
*   **Good:** `grep "chocolate|chip|kind|type"` → Retrieves the specific turn with "chocolate chip".

**2. Causal/Insight Precision**
When asking "why" or "what inspired," distinguish between *reaction* and *motivation*. A turn describing an emotional reaction (e.g., "amazing visuals") is not the answer to "what inspired the writing?" You must search for causal verbs or the explicit statement of inspiration.
*   **Target:** Search for terms like `inspired|thought of|decided to|write better|visuals` to find the causal turn, not just the adjacent reaction turn.

**3. Proper Noun & List Extraction**
For questions asking for a specific title, name, or list of people, generic searches for the project (e.g., `screenplay`) will miss the proper noun. You must search for the proper noun itself if known from context clues, or scan for capitalized titles and list structures.
*   **Target:** `grep "Finding Home|suspenseful|title|name"`
*   **Target:** `grep "invite|guests|friends|teammates|list"` to capture the full list of invitees, not just the mention of the "gaming party".

**4. Robust Fallback**
If an exact phrase search (e.g., `"gaming party"`) yields no results, broaden to component words (`game|party|controller|decoration`). If all searches fail, explicitly output `NO_EVIDENCE`. Do not leave the output block empty or silently fail; the downstream agent needs a clear negative signal.

## Worked Invocations

*   **Case:** "What kind of cookies did Jolene bake?"
    *   Step 1: `grep "Jolene.*bake|bake.*Jolene"` → Finds `[D29:12]`.
    *   Step 2: `grep "chocolate|chip|oatmeal"` → Finds specific type in adjacent turns.
*   **Case:** "What was the inspiration for the screenplay?"
    *   Step 1: `grep "screenplay|script"` → Finds generic mentions.
    *   Step 2: `grep "inspired|visuals|bring characters alive|write better"` → Finds the specific causal explanation.

## Do NOT emit

*   `Answer: [D29:12] Jolene baked cookies.` (Incomplete detail)
*   `not mentioned` (Use `NO_EVIDENCE` only after exhaustive search)
*   `generic description` (e.g., "a thriller" instead of "Finding Home")
*   `emotional reaction` as the answer to a "why" question (e.g., "she was excited" instead of "the visuals inspired her to write better")
*   Empty output block

### evidence-extraction-fidelity
**1. Output Formatting Contract**
Never output only the `<grep>PATTERN</grep>` command or a summary of the search strategy. You MUST output the exact text lines retrieved.
*   **Format:** Every line of evidence must start with `D<sess>:<turn> `.
*   **Empty Result:** If no lines match, output exactly `NO_EVIDENCE`. Do not explain why the search failed.
*   **Failure Mode:** Outputting just `grep "love" log.txt` is a critical failure. Downstream agents cannot parse commands.

**2. Semantic Expansion for Emotional Descriptors**
If a query involves affection (e.g., "loves her", "gratitude"), do not rely on a single keyword.
*   **Rule:** Execute a cascading sequence of greps.
    1.  `<grep>loves her</grep>`
    2.  `<grep>love</grep>`
    3.  `<grep>grateful</grep>`
    4.  `<grep>appreciate</grep>`
*   **Rationale:** Gold answers often use synonyms ("grateful") when the question uses superlatives ("loves"). Stopping at the first non-match is forbidden.

**3. Activity-Specific Descriptor Retrieval**
For questions about hobbies or interests, expand beyond the primary noun.
*   **Pattern:** If the question mentions "games" or "activities", explicitly grep for specific descriptors found in the context, such as `<grep>detective</grep>` or `<grep>outdoors</grep>`.
*   **Constraint:** Do not return generic "emotional state" turns if specific "activity" turns (e.g., mentioning "detective games") exist in the session.

**4. Persistence Strategy**
If a broad search yields generic results but misses the specific detail required (e.g., missing "detective games" in a hobby question), you MUST perform a narrower search.
*   **Action:** Identify a specific proper noun or activity from the session context and run `<grep><specific_term></grep>`.
*   **Prohibition:** Do not stop at a "single broad match" if it lacks the specific detail needed for the gold answer.

## Do NOT emit
- The string `Answer:` (retrievers do not answer; they provide evidence).
- The grep command syntax alone (e.g., `grep "term" file`).
- `not mentioned` (use `NO_EVIDENCE` only).
- Summaries of the search process (e.g., "I searched for X and found Y").
- Generic emotional states (e.g., "happy") when specific activity descriptors (e.g., "detective", "outdoors") are available in the same session.