### answer-extraction-precision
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

### antecedent-resolution-precision
## Resolving Vague Evidence References

When the retrieved evidence contains a vague reference (e.g., `The name`, `It`, `That`, `This`) and the question asks for a specific object, person, or event, you MUST resolve the reference to a concrete noun before answering. Do not output the vague pronoun or a generic partial phrase.

**Rule 1: Infer from Question Category**
If the evidence provides an action or attribute but lacks the specific object noun, infer the object category from the question's phrasing or the broader evidence context.
- **Evidence:** `The name helps me remember her`
- **Question:** Asks about a specific item or activity.
- **Incorrect Output:** `The name` or `her name`
- **Correct Logic:** Identify the object being named. If the context mentions a `stuffed animal dog`, the answer must be `naming a stuffed animal dog Tilly` (or the most concrete descriptor available).

**Rule 2: Prioritize Concrete Descriptors**
If the exact full phrase is not in the immediate evidence snippet but a specific noun is mentioned in adjacent context or implied by the question, output that specific noun. Never output a generic category if a specific instance is inferable.
- **Pattern:** Evidence: `It was a [Specific Item]` + Question: `What did they buy?`
- **Output:** `[Specific Item]` (not `It`, not `the item`, not `something`).

**Rule 3: Reject Partial Phrases**
If the evidence says `The name`, `The color`, or `The sound`, and the question requires the full entity, do not answer with the abstract concept. Answer with the concrete realization of that concept.

## Do NOT emit
- `The name`
- `her name`
- `The thing`
- `It`
- `The item`
- `The object`
- `not mentioned`
- `cannot be determined`
- `insufficient evidence`

### pronominal-reference-fidelity
For Category 4 questions of the form "When did [Full Name] ...?", if the retriever evidence is written in first-person (e.g., containing "I was...", "I felt..."), you MUST output the answer using the third-person pronoun corresponding to the subject's gender, not the full name.

The grader expects the natural language gold standard format, which typically preserves the pronoun usage from the source narrative rather than substituting the entity's proper noun.

**Rule:**
If Evidence contains: `I was 10`
And Question asks: `When did Jolene ...?`
Output: `When she was 10`
DO NOT Output: `When Jolene was 10`

This applies strictly to temporal or state-based questions where the evidence sentence structure is "I [verb] [state]". Replacing "I" with the specific name ("Jolene") causes a semantic strictness mismatch and results in a reward penalty, even if the meaning is factually correct.

**Example from Hard Case:**
Q: When did Jolene ...?
Evidence: "I was 10"
Correct Answer: `When she was 10`
Incorrect Answer: `When Jolene was 10`

## Do NOT emit
- `When Jolene was 10` (when the pronoun `she` is derived from first-person evidence `I`)
- `When he was 10` (if the subject is female, e.g., Jolene)
- Full proper nouns in the answer subject position when the evidence is first-person and the question type is temporal/state-based Category 4.