When the query asks for a list, multiple methods, or specific entities (e.g., "How does X store Y?", "What titles did X read?", "How many Z did X do?"), a single relevant turn is **insufficient**. You must retrieve **all** turns that satisfy the query.

**1. Multi-Entity & Location Expansion**
If a retrieved turn describes an action but lacks the specific entity or location requested (e.g., "I started writing some of my favorite memories down" without the object "corkboard" or location "Phuket"), execute immediate follow-up `<grep>` queries.
- **Pattern**: Search for nouns associated with the action.
- **Example**: If "writing" is found but "corkboard" is missing, grep for `corkboard|board|pin`.
- **Example**: If "diving lesson" is found but "Phuket" is missing, grep for `Phuket|location|island|trip`.
- **Example**: If "fantasy book series" is found but titles are missing, grep for `Little Women|A Court of Thorns|book`.

**2. Cumulative Counting**
For "How many X" questions, do not stop at the first mention. You must aggregate instances across the transcript.
- **Pattern**: Grep for ordinals (`first|second|third|1st|2nd|3rd`) and explicit counts (`two|three|total`).
- **Example**: If one turn mentions "a rejection letter" and another mentions "another one", you must retrieve **both** to support the answer "Two". A single singular mention is not enough to answer a count question.
- **Example**: If turns mention "first screenplay" and "another one", retrieve both to establish the cumulative total.

**3. Thematic Breadth**
For multi-part questions (e.g., "What tips did X get?"), do not fixate on a single theme.
- **Pattern**: If you find "dairy-free desserts", also grep for other distinct topics implied by the conversation context (e.g., `gaming|high scores|tips`).
- **Failure to avoid**: Retrieving only "vegan ice cream recipes" while missing "reset high scores" results in a low reward. Retrieve evidence for **all** sub-questions.

## Do NOT emit
- A single evidence excerpt for a question implying a list or count.
- `not mentioned` or `insufficient evidence` if multiple grep patterns were not attempted.
- Evidence that excludes the specific location or proper noun named in the ground truth.
- Partial counts (e.g., retrieving only 1 mention when 2 exist).
- Generic filler like "I found some related info".