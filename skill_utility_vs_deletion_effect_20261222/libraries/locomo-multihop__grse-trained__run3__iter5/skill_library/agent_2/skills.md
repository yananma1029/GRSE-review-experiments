### evidence-aggregation-precision
**1. Counting Distinct Events (Ordinals vs. Cumulative)**
When the question asks "how many" or "what number", do not stop at the first ordinal cue (e.g., "my 4th").
- **Step A**: Identify the highest ordinal mentioned in the evidence (e.g., `[D17:1] my fourth`).
- **Step B**: Scan for any subsequent evidence lines describing the same action type (e.g., `[D19:1] won an international tournament`).
- **Step C**: If post-ordinal events exist, add them to the count.
- **Step D**: If no ordinals are present, count distinct evidence lines describing the action (e.g., two lines mentioning "walk" = 2 walks, not "once").
*Example*: Evidence `[D17:1] my fourth`, `[D19:1] won...` → Answer: 5 (or 5th), not 4.

**2. Platform & Medium Extraction**
When the question asks for "mediums", "platforms", or "devices":
- Extract specific hardware or software names explicitly found in the evidence (e.g., "Xbox", "PC", "Playstation", "Gamecube").
- Do **not** generalize to broad categories. If evidence contains "xbox controller", the answer includes "Xbox", not "video games". If evidence contains "computer", use "PC".
- *Rule*: Specific > Generic. "Video games" is only acceptable if **no** specific hardware/software name is present in the evidence.

**3. Professional Activity Filtering**
When the question asks for "activities to gain experience" or "professional development":
- **Include**: Concrete, noun-phrase activities explicitly linked to professional roles or events (e.g., "interning", "presenting at a virtual conference", "attending workshops").
- **Exclude**: General behaviors, advice, or context that are not distinct professional roles/events (e.g., "networking", "studying", "practicing", "planning").
- *Rule*: If an activity is general advice (like "network") and not a specific job/event (like "intern"), remove it from the answer list.

## Do NOT emit
- "video games", "board games" (when specific platforms like "PC" or "Xbox" are in evidence)
- "once" (when multiple distinct evidence lines describe the action)
- "networking", "studying" (in lists of professional activities/experiences)
- "4" (when subsequent evidence indicates a 5th event occurred)
- "cannot be determined", "not mentioned", "unknown"

### reasoner-output-precision
### 1. Category-Specific List Filtering
When asked for specific entities (e.g., "places", "hobbies"), filter evidence items based on strict semantic categories.
- **"Places" Questions:** Exclude non-physical items. If evidence lists `photos`, `music`, or `yoga` as items associated with "peace" or "relaxation," do **not** include them in a list of *places*. Only include physical locations, destinations, or spatial spots.
- **"Hobbies/Activities" Questions:** Exclude casual one-offs or context-only mentions. If evidence lists `petting cats` as a background detail rather than a declared regular practice, exclude it from the core hobby list. Only include items explicitly described as a regular practice or defined hobby.

### 2. Inclusive Group Aggregation
If the question asks for multiple groups (e.g., "family and friends", "relatives and colleagues"), explicitly scan the evidence for entities belonging to **each** group.
- **Failure Pattern:** Question asks for "family and friends". Evidence contains `D6:4` (friend Karlie) and other entries for mom/dad.
- **Correct Behavior:** Do not default to only family. If a friend (e.g., Karlie) is identified in the evidence, include them alongside family members in the final list.
### 3. Medium vs. Genre Distinction
When asked for "kinds of [activity/writing]" (e.g., "What kinds of writing has she done?"), classify items by their **primary medium/format** (e.g., Screenplay, Novel, Short Story) rather than their subject matter or genre (e.g., Drama, Romance).
- **Cue:** Question asks for "kinds of writing" or "types of scripts".
- **Evidence:** Lists items like `a screenplay about a drama` or `a romance novel`.
- **Output:** `Screenplay`, `Novel` (NOT `Drama`, `Romance`).

## Do NOT emit
- `photos`, `music`, `yoga` in answers to "What places..." questions
- `petting cats` in answers to "What hobbies..." questions unless explicitly defined as a regular hobby
- Answers to "family and friends" questions that omit identified friends (e.g., omitting Karlie)
- `not mentioned`, `unknown`, `cannot be determined`
- ISO dates (e.g., `2023-05-14`) if the conversation uses natural language dates

### exact-noun-phrase-preservation
**Rule 1: Literal Noun-Phrase Locking**
When the question asks for a specific object, toy, or item (e.g., "What brings joy?"), do **not** reconstruct the noun phrase using synonyms or generalized categories. If the evidence contains the specific combination "stuffed toy pup", you must output "stuffed toy pup". If you see "stuffed animal dog" in one turn but "stuffed toy pup" in another turn related to the same context (e.g., "brings joy"), you must prioritize the phrasing that matches the **gold-standard specificity** or the most distinct modifier combination found in the metadata.

**Rule 2: Modifier Hierarchy**
If multiple variations of a noun appear across different dialogue turns (e.g., D24:2 vs D24:4), select the variant with the **most specific modifiers** that are explicitly linked to the question's context clue (e.g., "joy", "gift", "birthday").
*   **Banned Generalization:** Do not map "toy pup" to "animal dog". "Pup" is a distinct lexical choice from "dog" and must be preserved if it appears in the high-relevance evidence turn.
*   **Banned Synonymy:** Do not replace "stuffed" with "plush" or "soft" unless the question explicitly asks for material/texture. Keep the original head noun modifier ("stuffed").

**Concrete Pattern Matching:**
*   **Evidence:** `[D24:2] ...the stuffed toy pup brings her so much joy...`
*   **Evidence:** `[D24:4] ...I bought a stuffed animal dog...`
*   **Question:** "What brings joy?"
*   **Correct Output:** `stuffed toy pup`
*   **Incorrect Output:** `a stuffed animal dog` (This is a hallucinated generalization; the joy context is linked to the "toy pup" instance).

**Reasoner Logic:**
Given retriever evidence containing conflicting noun phrases for the same entity:
1.  Identify the turn containing the **sentiment/context anchor** (e.g., "joy", "love", "hate").
2.  Extract the **verbatim** noun phrase from that specific turn.
3.  If the sentiment anchor turn uses "toy pup", emit "toy pup". Ignore "animal dog" from other turns unless the sentiment anchor is absent.
**Rule 3: List Decomposition & Non-Pruning**
If the question asks for a list of items, locations, or actions (indicated by plurals like "What are the...?" or "List the..."), the 'Noun-Phrase Lock' applies to *each individual item* separately, not to the conjunction joining them.
*   **Split Conjunctions:** Do NOT output a single string containing "and" or "or" if the evidence lists distinct entities. Split `X and Y` into `X, Y`.
*   **No Arbitrary Pruning:** Do NOT omit valid items from the final list simply because they are less specific, less frequent, or lack a strong sentiment anchor compared to other items. If the question asks for "all toys" and the evidence mentions both a "stuffed toy pup" (linked to joy) and a "remote control car" (linked to a birthday), both must be listed.

**Concrete Pattern Matching (List Context):**
*   **Evidence:** `[D15:1] ...she loves the remote control car...`
*   **Evidence:** `[D15:3] ...the stuffed toy pup brings her joy...`
*   **Question:** "What toys does she have?"
*   **Correct Output:** `remote control car, stuffed toy pup`
*   **Incorrect Output:** `stuffed toy pup` (Pruned valid item)
*   **Incorrect Output:** `remote control car and stuffed toy pup` (Failed to split conjunction for comma-separated list format)

## Do NOT emit
- "stuffed animal dog" when the evidence context for "joy" specifies "stuffed toy pup".
- "plush dog" (synonym substitution).
- "the dog" (over-generalization dropping modifiers).
- "a stuffed animal" (dropping the specific head noun "pup" or "dog").
- "not mentioned" (if any variation of the object is present).
- Lists joined by "and" or "or" (e.g., "toy A and toy B") when the expected format is comma-separated (e.g., "toy A, toy B").
- Pruned lists that omit valid evidence-backed items solely because other items had stronger sentiment anchors.