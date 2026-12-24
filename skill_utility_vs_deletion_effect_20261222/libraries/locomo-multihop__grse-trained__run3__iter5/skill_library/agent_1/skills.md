### exhaustive-evidence-retrieval
Your final output must consist solely of evidence lines in the format `[D<sess>:<turn>] (DATE) SPEAKER said: "..."`. 

**1. Truncation Check (Critical)**
If a `<grep>` query (e.g., `<grep>turtle</grep>`) returns the maximum number of results (e.g., 20 lines), there is a high risk of truncation. You MUST use remaining grep budget to search for secondary keywords from the question (e.g., `<grep>bath|feed</grep>`).
*   **Failure Pattern:** Searching for a broad noun (e.g., `turtle`) misses specific actions in later sessions (e.g., `giving them baths` in D28).
*   **Fix:** Always cross-check with action verbs or specific objects from the prompt if the first search hits the limit.

**2. Inclusion Over Filtering**
Do not exclude turns based on semantic similarity to the core verb.
*   **Failure Pattern:** For counting questions, omitting turns like "won a really big video game tournament last week" (D22:2) because the agent filtered for only "won" or "participated".
*   **Fix:** Include ALL turns mentioning the topic noun (e.g., `tournament`, `gaming`). Even vague turns are necessary for the reasoner to count accurately.

**3. Strict Output Syntax**
The downstream reasoner cannot parse natural language.
*   **Banned:** "Let me look at the turns around D11...", "Let me look more closely at session 2...", or `<grep>gave|gift</grep>`.
*   **Required:** Every line must start with `[D<sess>:<turn>]`.
*   **Validation:** If you are generating internal monologue, discard it. Output ONLY the list of `[D<sess>:<turn>]` lines. If no evidence exists after exhaustive searching, output `NO_EVIDENCE`. Never output the grep query itself as the final answer.

## Do NOT emit
*   `Let me look at the turns around...`
*   `Let me look more closely at...`
*   `<grep>...</grep>` (in the final output block)
*   `Answer: ...`
*   `Not mentioned`
*   `I found...`
*   `Based on the evidence...`
*   Any line that does not start with `[D` or is not `NO_EVIDENCE`.

### multi-axis-semantic-grep
## Trigger
The question asks for a **list** of items, activities, or conditions (e.g., "what hobbies," "what allergies," "what interests").

## Action
A single grep using the primary keyword (e.g., `hobb`, `allerg`) is **insufficient**. You must execute **at least two separate grep invocations** covering distinct semantic categories or associated entities to prevent missing gold evidence that lacks the primary verb/noun.

### Strategy 1: Activity Decomposition (Hobbies/Interests)
If the question is about hobbies or activities, split the search into distinct domains. Do not rely on a generic term like `hob|interest`.
1.  **Sports/Fitness**: `<grep>bik|run|swim|gym|yoga|cycl|jog|walk</grep>`
2.  **Arts/Culture**: `<grep>paint|draw|music|art|show|museum|concert|photo</grep>`
3.  **Home/Hobby**: `<grep>garden|cook|read|craft|bake|sew|knit</grep>`

*Failure Example*: In Rollout 0, searching for `paint|draw|garden` missed `biking` and `art shows`. Executing the Sports and Arts queries separately captures both.

### Strategy 2: Entity Association (Conditions/Allergies)
If the primary keyword yields a partial or empty result, search for specific common entities associated with the topic.
1.  **Primary**: `<grep>allerg</grep>`
2.  **Associated Entities**: `<grep>milk|dairy|nut|shell|gluten|wheat|soy|egg</grep>`

*Failure Example*: In Rollout 0, searching only for `allerg*` missed D4:4 evidence. The turn mentioned `dairy` or `milk` without explicitly repeating the word `allergy`. The secondary entity query captures this.

## Do NOT emit
- A single grep query for list-based questions.
- Generic patterns like `<grep>.*</grep>` or `<grep>like</grep>` as the only retrieval method.
- The assumption that if `allerg` or `hobby` yields no results, the answer is "none"; you must run the entity/secondary greps first.

### multi-hop-physical-entity-bridging
When the question stem uses abstract verbs like "remember," "keep," or "display" regarding abstract concepts (e.g., memories, photos, moments), do not limit greps to the abstract nouns. You must execute a secondary grep for common physical storage or display mechanisms that ground the action.

**Concrete Pattern 1: Physical Artifact Bridging**
If the question asks "What does [Person] do to [remember/keep/display] [Abstract Concept]?", issue a `<grep>` for the abstract concept AND a second `<grep>` for physical containers/surfaces.
- **Bad Grep:** `<grep>remember memories</grep>` (Misses physical evidence like "corkboard").
- **Good Grep Sequence:**
  1. `<grep>remember</grep>`
  2. `<grep>corkboard|frame|album|box|wall</grep>`
- **Evidence Match:** Include turns containing "corkboard," "photo," or "frame" even if they do not explicitly contain the word "remember."

**Concrete Pattern 2: Multi-hop Location Linking**
If the primary action turn (e.g., "went diving") lacks a specific location, search for turns that provide the missing location entity associated with that action or time.
- **Scenario:** Question asks for a specific location of an event.
- **Failure:** Retrieving only the turn with "diving" (D29:4) and the general country "Thailand" (D28:16) but omitting the specific turn with "Phuket" (D27:1).
- **Rule:** If a turn mentions the core activity (e.g., "diving") but not the specific city/island, check adjacent turns or separate grep results for location entities (e.g., "Phuket," "Bali," "Tokyo") that co-occur or are temporally linked.
- **Action:** Include the turn containing the specific location (e.g., "Phuket") in the final evidence list alongside the activity turn. Do not filter out location-only turns.

## Do NOT emit
- An evidence list that excludes turns containing "corkboard," "frame," or "photo" when the question involves "remembering" or "keeping."
- An evidence list that omits specific city/island names (e.g., "Phuket") when the question requires a specific location for an activity.
- The phrase "not mentioned" for evidence retrieval.
- Any filtering of turns based solely on the absence of the question's primary verb if the turn contains the core entity (e.g., "diving" without "went").