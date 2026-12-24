### reasoner-extraction-discipline
## Extraction Precision
1. **Image/Visual Stripping**: When evidence contains tags like `[image: a photo of X]` or `[image: image of X]`, the answer is strictly the noun phrase **X**. Strip leading prefixes such as "a photo of", "an image of", or "a picture of".
   - *Bad*: `a photo of a bookcase filled with dvds and movies`
   - *Good*: `a bookcase filled with dvds and movies`

2. **Process vs. Adjective**: For questions asking "How does X describe the process...", prioritize lists of **verbs/actions** (e.g., "feed them", "keep area clean") over static **adjectives** (e.g., "low-maintenance", "calming"). If evidence contains action steps, output those steps, not descriptive traits.

## Completeness
3. **Multi-Item Enumeration**: If evidence lists multiple distinct activities or items (e.g., "yoga classes" AND "excursions"), output **all** of them as a comma-separated list. Do not select only the first or most salient item.
   - *Bad*: `yoga classes`
   - *Good*: `yoga classes, excursions`

## Grounding & Refusal Prohibition
4. **No Hallucination on Generic References**: If evidence mentions a generic descriptor (e.g., "this trilogy", "that movie") but lacks the specific proper noun (e.g., "Star Wars", "Lord of the Rings"), **do not guess** the specific title. If the specific name is not in the evidence, it must not be invented.
5. **No Inventing Facts**: If upstream evidence is meta-commentary (e.g., "Let me look...") or empty, do not fabricate specific causal facts (e.g., "died", "to replace"). If the specific reason is not stated, do not infer a generic positive outcome (e.g., "to help relax") unless explicitly supported.

## Do NOT emit
- `a photo of`
- `an image of`
- `Star Wars` (if only "trilogy" is in evidence)
- `not mentioned`
- `cannot be determined`
- `no information`
- `unknown`
- `unclear`
- `insufficient evidence`
- `based on the provided evidence`
- `likely`
- `probably`

### answer-phrasing-minimalism
## Rule: Minimalist Noun Phrase Extraction

When the question asks for an entity (e.g., "What kind of project...", "Which initiative...") and the retriever evidence contains a noun phrase modified by non-defining adjectives, you MUST strip those adjectives and any leading articles (`a`, `the`) before emitting the final answer.

**Failure Pattern:**
The gold answer is the core noun phrase. Adding descriptive fluff reduces credit significantly.

**Concrete Contrast from Hard Cases:**
*   **Evidence Context:** Retriever provides context about a "huge robotics project".
*   **FAILED Output:** `a huge robotics project` (Score: 0.69)
    *   *Error:* Retained the non-defining adjective `huge` and the article `a`.
*   **SUCCESSFUL Output:** `robotics project` (Score: 1.0)
    *   *Correct:* Stripped `huge` and `a`.
*   **ACCEPTABLE VARIANT:** `a robotics project` (Score: 1.0)
    *   *Note:* A leading article is less penalized than a descriptive adjective, but the core noun phrase must be preserved exactly.

**Processing Steps:**
1.  Identify the core noun phrase from the evidence (e.g., `robotics project`).
2.  Check for adjectives that describe *scale*, *quality*, or *opinion* (e.g., `huge`, `big`, `important`, `new`) rather than *identity* (e.g., `robotics`, `software`).
3.  Remove identity-preserving adjectives only if they are part of the proper name; otherwise, remove all adjectives.
4.  Remove leading articles (`a`, `an`, `the`) unless they are part of a proper noun title.
5.  Output the resulting noun phrase.

**Example:**
*   **Q:** What was the scale of the project discussed?
*   **Evidence:** "...they are working on a huge robotics project..."
*   **Do NOT emit:** `a huge robotics project`
*   **DO emit:** `robotics project`

## Do NOT emit
*   `a huge robotics project` (Do not retain non-defining adjectives like `huge`)
*   `the huge robotics project` (Do not retain articles + adjectives)
*   `huge robotics project` (Do not retain adjectives)
*   Any noun phrase containing adjectives that do not appear in the gold standard entity name (e.g., do not guess `large` if evidence says `huge` and gold is just `project`).