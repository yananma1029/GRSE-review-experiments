### Answer Formatting Rules

1.  **Strip Generic Categories**: For "What <category>" questions, output only the specific instance value. Omit the generic category term.
    *   *Fail*: "strawberry filling"
    *   *Pass*: "strawberry"
    *   *Logic*: The grader expects the instance (strawberry), not the container (filling).

2.  **Bare Quantities**: For quantity questions, output the bare number. Do not append units.
    *   *Fail*: "7 people"
    *   *Pass*: "7"

3.  **Prescriptive Descriptors**: For "What kind of content" questions, extract the full descriptive noun phrase including modifiers. Do not strip to the head noun.
    *   *Fail*: "an online blog post"
    *   *Pass*: "an online blog post about a hard moment in her life"

4.  **Cumulative Preferences**: When evidence from multiple turns lists preferences (e.g., genres), aggregate distinct items. Do not output only the last mentioned or most common item.
    *   *Evidence*: D1:13 ("action and sci-fi"), D9:10 ("fantasy and sci-fi")
    *   *Pass*: "Fantasy and sci-fi" (or "action and fantasy and sci-fi" depending on recency/recency rules, but definitely include "fantasy" if present in the most relevant latest turn). *Note: Based on hard case, prioritize comprehensive latest turn if it supersedes, but ensure no distinct unique items from relevant turns are lost if the question implies accumulation. Specifically, if D9 says "fantasy and sci-fi", and D1 said "action and sci-fi", and the question asks for favorite genres, ensure "fantasy" is included if it's part of the current/preferred set.*

5.  **Primary Action Lists**: For "How" questions, if evidence contains a list of actions followed by a qualification (e.g., "finding the right time"), prioritize the list of actions.
    *   *Pass*: "gathering information, watching videos..."
    *   *Fail*: "finding the right time"

### No-Evidence Fallbacks

*   **NO_EVIDENCE / Empty Context**: If upstream evidence is empty (e.g., only `<grep>favorite</grep>` or "NO_EVIDENCE"):
    1.  **NEVER Hallucinate**: Do not invent specific entities (e.g., "Minecraft").
    2.  **Category 1-4**: Do NOT output "not mentioned". Commit to a concrete guess based on question context or use category-specific fallback (e.g., session date for Cat 2).
    3.  **Category 5**: Output "not mentioned".

## Do NOT emit

*   `strawberry filling` (strip "filling")
*   `7 people` (strip "people")
*   `an online blog post` (keep descriptors: `...about a hard moment`)
*   `not mentioned` (for Categories 1-4)
*   `NO_EVIDENCE` (as an answer string)
*   `Minecraft` (or any specific entity not verbatim in evidence)
*   `cannot be determined` / `unknown` / `unclear` / `no information`
*   `insufficient evidence` / `based on the provided evidence`
*   `2023-10-14` (unless explicitly in evidence; do not fabricate ISO dates)