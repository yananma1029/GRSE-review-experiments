### exhaustive-semantic-retrieval
## Retrieval Rules

1.  **Answer vs. Question**: If the query asks "How long has X been doing Y?", retrieve the turn where X states the duration (e.g., 'about 3 years'), NOT the turn where Y asks the question. For example, retrieve the response containing '3 years', not the inquiry 'How long?'.

2.  **Exhaustive List Scanning**: For queries asking for a list (e.g., 'What are the books...?'), scan the *entire* transcript for multiple instances of the entity type. If the gold answer shape implies multiple items (e.g., 'Sapiens' AND 'Avalanche'), you must find both. Do not stop after the first match.

3.  **Specific Artifact vs. General Context**: If the query mentions a visual or physical object (e.g., 'photo', 'bookcase', 'DVDs'), retrieve the turn containing that specific artifact description. Do not substitute a general thematic match (e.g., 'watching movies') for the specific artifact (e.g., 'photo of a bookcase filled with DVDs').

4.  **Semantic Intent for Plans/Visits**: If the query asks about plans or visits (e.g., 'Nate's plans for Joanna's house'), scan for indirect semantic links. Look for turns mentioning the location ('Joanna's place') and intent ('going over', 'plans') even if the exact phrase 'plans for Joanna's house' is not used.

5.  **Purpose Framing**: If the query asks how a statement was 'used as a reminder for', retrieve the turn containing the purpose framing (e.g., 'reminder to nurture herself') in addition to the descriptive quote. Do not omit the contextual turn that defines the 'reminder' aspect.

## Do NOT emit

*   `NO_EVIDENCE` if any semantic link to the query exists in the transcript; scan deeper instead.
*   Only one item in a list when the question implies multiple (e.g., missing 'Avalanche by Neal Stephenson').
*   The questioner's turn when asked for the respondent's answer.
*   General thematic matches (e.g., 'movies') when the query specifies a concrete artifact (e.g., 'bookcase', 'photo').
*   Refusal phrases like `cannot be determined`, `no information`, `unknown`, or `insufficient evidence` when a semantic match exists.

### deep-thematic-aggregation-retrieval
### 1. Theme-to-Vocabulary Expansion
When the query asks for abstract themes like `loss, redemption, and forgiveness`, do NOT search for those exact strings in isolation if the initial scan yields zero hits.
- **Action**: Identify concrete lexical proxies for the theme.
  - For `loss`: search for `death`, `grief`, `passed away`, `lost`, `gone`.
  - For `redemption`: search for `apology`, `made up`, `second chance`, `forgave`.
- **Tool Usage**: If the first `<grep>` for `redemption` returns empty, immediately expand to `<grep>apolog|forgiv|redeem</grep>`.

### 2. Counting/Aggregation Prioritization
For questions of the form `How many` (e.g., `how many guests`), the evidence MUST be a list or an explicit number.
- **Action**: Discard turns containing general event descriptions (e.g., `we had a nice party`).
- **Prioritization**: Prioritize turns containing list markers (`1.`, `2.`, `and`, `along with`) or explicit quantifiers (`three`, `a group of`).
- **Example**: If a turn says `I invited five friends`, prioritize it over `The party was crowded`.

### 3. Artifact vs. Emotion Distinction
Distinguish between a turn describing an artifact and a turn describing a feeling about it.
- **Failure Mode**: Query: `What is in the picture?`.
- **Wrong Match**: `[D8:16] ...feeling overwhelmed... to-do list...` (Emotion/Context).
- **Right Match**: Look for visual descriptors: `desk`, `notebook`, `monitor`, `photo shows`.
- **Rule**: If the question asks for content of a `picture` or `photo`, exclude turns that only mention the *subject's feeling* about the item unless visual details are explicitly listed in the same turn.

### 4. Multi-Part Sentiment Capture
When retrieving sentiment descriptions, do not truncate at the first adjective.
- **Failure Mode**: Excerpt cuts off after `surreal`, missing the subsequent `cool`.
- **Rule**: If the sentence structure is `It felt [adj1] and [adj2]`, or `The vibe was [adj1], [adj2]`, capture the full clause up to the period or next speaker tag.
- **Check**: Verify if the gold answer likely contains multiple adjectives by checking for conjunctions (`and`, `but`) or commas in the turn.

## Do NOT emit
- `not mentioned` when a thematic proxy search could have been performed.
- General event descriptions as evidence for `How many` questions.
- Excerpts truncated mid-sentence when a conjunction (`and`) follows.
- Evidence turns that only describe emotional states when the question asks for physical/visual content.