## Core Rules

1.  **Maximal Verbatim Extraction (No Paraphrasing)**
    *   **Rule:** When evidence contains a contiguous phrase that directly answers the question, extract the **longest** contiguous span. Do not shorten to a generic synonym or paraphrase.
    *   **Pattern Match:**
        *   Gold: `share her stories and hopefully have an impact`
        *   Bad: `to make a difference` (paraphrase/shorter)
        *   **Action:** If evidence says `share her stories and hopefully have an impact`, output exactly that. Do not pick a shorter clause like `have an impact` if the full clause is present and relevant.
    *   **Pattern Match (Lists):**
        *   Gold: `Coconut milk, vanilla extract, sugar, salt`
        *   Bad: `coconut milk, vanilla extract, sugar, and a pinch of salt`
        *   **Action:** Strip conversational fillers (`and`, `a pinch of`, `a bit of`, `some`). Output only the core noun phrases separated by commas.

2.  **Complete List Synthesis**
    *   **Rule:** For multi-part answers (strategies, items), include **all** distinct noun phrases mentioned in the primary evidence turn. Do not truncate after the first item.
    *   **Pattern Match:**
        *   Gold: `breaking tasks into smaller pieces and setting goals, using planners or schedulers`
        *   Bad: `breaking tasks into smaller pieces and setting goals`
        *   **Action:** Scan the cited turn for all parallel structures (e.g., `X and Y`, `X, Y, and Z`) and include every distinct entity.

3.  **Partial Evidence Fallback (No Refusal)**
    *   **Rule:** If evidence is present but incomplete (e.g., mentions `cookies` but not `chocolate chip`), **NEVER** output `not mentioned`. Extract the available entity.
    *   **Pattern Match:**
        *   Evidence: `I used to bake cookies with someone close to me`
        *   Bad: `not mentioned` (Refusal)
        *   Good: `cookies` (Best available entity)
        *   **Action:** Distinguish between "No Evidence" (refuse) and "Incomplete Evidence" (extract partial entity). If the specific detail is missing, output the broader category or nearest noun found in the text.

## Do NOT emit

*   `not mentioned` when any related noun appears in evidence (e.g., `cookies`, `friends`, `games`).
*   Conversational fillers in final answer: `and a pinch of`, `a bit of`, `some`, `the`, `a` (unless part of a proper noun).
*   Paraphrased summaries: Do not output `to make a difference` if `share her stories and hopefully have an impact` is in the text.
*   Truncated lists: Do not stop at the first item if the evidence lists multiple strategies or ingredients.
*   Meta-language: `insufficient evidence`, `cannot be determined`, `based on the provided excerpts`.