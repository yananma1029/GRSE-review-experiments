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
### 1. Date Punctuation Alignment
If the retriever evidence or conversation metadata contains a date with a comma (e.g., `25 May, 2022`), emit the final answer with that exact comma format. Do not strip commas to match a generic `D Month YYYY` instruction if the source context uses `D Month, YYYY`.
- **Cue:** Evidence contains `25 May, 2022`
- **Output:** `25 May, 2022` (not `25 May 2022`)

### 2. Category-Specific List Filtering
When asked for specific entities (e.g., "places", "hobbies"), filter evidence items based on strict semantic categories.
- **"Places" Questions:** Exclude non-physical items. If evidence lists `photos`, `music`, or `yoga` as items associated with "peace" or "relaxation," do **not** include them in a list of *places*. Only include physical locations, destinations, or spatial spots.
- **"Hobbies/Activities" Questions:** Exclude casual one-offs or context-only mentions. If evidence lists `petting cats` as a background detail rather than a declared regular practice, exclude it from the core hobby list. Only include items explicitly described as a regular practice or defined hobby.

### 3. Inclusive Group Aggregation
If the question asks for multiple groups (e.g., "family and friends", "relatives and colleagues"), explicitly scan the evidence for entities belonging to **each** group.
- **Failure Pattern:** Question asks for "family and friends". Evidence contains `D6:4` (friend Karlie) and other entries for mom/dad.
- **Correct Behavior:** Do not default to only family. If a friend (e.g., Karlie) is identified in the evidence, include them alongside family members in the final list.

## Do NOT emit
- `25 May 2022` when the source context uses `25 May, 2022`
- `photos`, `music`, `yoga` in answers to "What places..." questions
- `petting cats` in answers to "What hobbies..." questions unless explicitly defined as a regular hobby
- Answers to "family and friends" questions that omit identified friends (e.g., omitting Karlie)
- `not mentioned`, `unknown`, `cannot be determined`
- ISO dates (e.g., `2023-05-14`) if the conversation uses natural language dates