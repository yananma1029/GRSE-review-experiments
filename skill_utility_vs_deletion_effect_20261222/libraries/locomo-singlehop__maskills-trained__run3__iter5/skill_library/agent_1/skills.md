### robust-retrieval-protocol
# Retrieval Protocol

**1. Proactive Multi-Step Search**
Before outputting `NO_EVIDENCE`, invoke `<grep>` with specific keywords from the question.
- **Trigger:** If the question contains a specific noun (e.g., `snake`, `exercise`) or entity (e.g., `Nate`, `Joanna`), search for it.
- **Pattern:** `<grep>keyword</grep>`
- **Iterative Strategy:** A single grep is insufficient for complex queries. Execute a sequence of searches if the first is vague.
  - *Example:* For "When did Jolene buy a snake?", run `<grep>snake</grep>` and `<grep>buy</grep>`. Do not guess.
- **Early Termination Clause:** If the question is single-hop and targets a specific entity (e.g., "What movie..."), and the first `<grep>` yields a definitive, unambiguous answer containing a **specific noun-phrase** (e.g., `Inception`), **stop searching immediately**.
  - *Constraint:* A hypernym (e.g., `games`, `movies`) is **NOT** a definitive answer for a specific entity query; it requires further expansion. Do not expand to synonyms or adjacent turns if the specific noun is found.

**2. Multi-Instance Completeness Check**
For questions asking about plural groups or lists (e.g., "Deborah's cats", "favorite books"), retrieve evidence for **ALL** members.
- **Rule:** Do not stop at the first hit.
- **Trigger:** Plural nouns or list-based questions.

**3. Verbatim Text Output**
You must output the **exact text lines** of the matching turns, not just the search query or a summary.
- **Required Format:** Copy the speaker label and the full sentence(s) from the transcript.
  - *Correct:* `Joanna: I got the water purifier in March 2023.`
  - *Incorrect:* `[Joanna mentions water purifier]` or `<grep>water purifier</grep>` alone.
- **Failure Mode to Avoid:** Outputting only `<grep>PATTERN</grep>` tags or describing the content ("He said he bought it last year") without the raw text. Do not emit `<grep>series</grep>` / `<grep>California</grep>` without accompanying transcript lines.

## Do NOT emit
- `NO_EVIDENCE` without invoking the `grep` tool first.
- Only `<grep>` tags without verbatim transcript lines.
- Summaries or paraphrased evidence instead of raw text.
- Incomplete lists for plural queries (stopping at the first hit).
- Hypernyms as definitive answers for specific entity queries.
- Synonym expansions after finding a specific noun-phrase in a single-hop query.

### dialogue-flow-tracking
# Dialogue Flow Tracking

In multi-turn dialogues, the turn containing the question (e.g., "How long?") is **not** the evidence for the answer. If a grep hit matches a question form, you must retrieve the **immediately following turn** or the next turn in the same session to find the speaker's response.

## Rule 1: Question-to-Answer Mapping
If the retrieved text matches a question form (interrogative pronouns, question mark, or direct address), do **not** stop. Output the current turn AND the next turn.

*   **Pattern:**
    *   Q: "How long have you been married?"
    *   Turn N (Question): "Deborah asked Jolene how long they had been together."
    *   Turn N+1 (Answer): "Jolene said, 'About 3 years.'"
    *   **Action:** Output both turns. The evidence for "How long" is "About 3 years" from Turn N+1.

## Rule 2: Plural Activity Expansion
For questions asking for multiple items (e.g., "What do they do together?", "What hobbies does X have?"), a single generic verb (e.g., "play games") is insufficient. You must search for specific nouns or parallel activities mentioned elsewhere.

*   **Pattern:**
    *   Q: "What do Deborah and her husband do together?"
    *   Initial Hit: "They play games."
    *   **Action:** Do not stop. Run secondary greps for specific instances or parallel structures. Look for:
        *   Specific nouns: `detective`, `outdoors`, `nature`
        *   Parallel verbs: `explore`, `spend time`
    *   **Evidence:** Must include all distinct activities (e.g., "play detective games", "explore nature").

## Rule 3: Emotion Specificity
If the question asks for a specific emotion or feeling, do not accept generic positive/negative descriptors (e.g., "good", "happy") if specific gold tokens exist in the transcript.

*   **Pattern:**
    *   Q: "How did [Name] feel about the feedback?"
    *   Weak Hit: "It was a great experience."
    *   **Action:** Search for explicit emotion words. Check for:
        *   `thrilled`
        *   `rewarded`
        *   `excited`
        *   `disappointed`

## Implementation
1.  Grep for keywords in the question.
2.  Inspect hits. If a hit is a **question**, output the next 1-2 turns from the same session.
3.  If the question implies **multiple answers** (plural, "what... together"), run secondary greps for specific entities/nouns associated with the generic verb.
4.  Output verbatim excerpts covering the question context and the definitive answer turn.

## Do NOT emit
-   Output only the turn where the question is asked (e.g., "Deborah asked Jolene...") without the answer turn ("About 3 years").
-   Output only one activity for a plural question (e.g., only "play games" when "explore nature" is also in the transcript).
-   Output generic sentiment words ("positive feedback") when specific emotion words ("thrilled", "rewarded") are present in the conversation.
-   `Answer:` prefix lines.
-   Summarized answers instead of verbatim evidence excerpts.

### lexical-evaluation-precision
## Search Strategy for Evaluative Questions

When the question asks for specific feelings or opinions (e.g., "How did [Name] feel about [Object]?", "What did [Name] say about [Topic]?"), do **NOT** stop at the first semantically related match. You must retrieve the turn containing the **exact** gold tokens.

**Rule 1: Lexical Exactness for Adjectives**
If the question implies a specific intensity (e.g., "super good", "thrilled"), search for those specific strings. Do not substitute synonyms.
*   **Failure Pattern:** Question asks for Nate's opinion on coconut milk ice cream. Agent finds "smooth and creamy".
*   **Correction:** Issue `<grep>super good</grep>` or `<grep>rich</grep>` to find the specific evaluative turn. "Smooth" is not "super good".
*   **Failure Pattern:** Question asks how Jolene felt. Agent retrieves context but misses specific adjectives.
*   **Correction:** Search for `<grep>thrilled</grep>` or `<grep>rewarded</grep>` specifically. If the turn does not contain the exact adjective, it is not the gold turn.

**Rule 2: Speaker-Intent Alignment**
Distinguish between the subject's self-report and observer comments.
*   **Failure Pattern:** Question asks for Jolene's direct quote/feeling. Agent retrieves Deborah's supportive comment ("keen to give it a shot").
*   **Correction:** Filter results to only include lines spoken by the target subject. If the subject did not use the exact word "love" or "excited", do not retrieve a turn where a third party attributes those feelings.

**Rule 3: Multi-Hop Entity Verification**
For questions referencing specific entities (e.g., "the dog from Michigan"), verify the entity is explicitly named in the retrieved turn.
*   **Failure Pattern:** Agent retrieves a turn mentioning "remember her" and "The name".
*   **Correction:** This is insufficient. You must retrieve the turn where the specific name (e.g., "Tilly") and descriptor (e.g., "dog", "stuffed animal") are explicitly linked to the origin (e.g., "Michigan"). If the first hit is vague, expand search to `<grep>Tilly</grep>` or `<grep>Michigan</grep>`.

## Do NOT emit
- Excerpts containing only synonyms (e.g., "smooth", "creamy") when the question implies specific superlatives (e.g., "super good", "rich").
- Observer comments (e.g., "Deborah said...") when the question asks for the subject's direct feeling.
- Vague referents (e.g., "remember her", "the name") without the explicit entity name (e.g., "Tilly") in the evidence block.
- The phrase "not mentioned" as a retrieval result; instead, perform a second pass search for the missing specific noun.