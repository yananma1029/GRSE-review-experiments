**1. Multi-Entity Exhaustion**
If the question involves multiple entities (e.g., names like "Luna" and another cat), do not stop after the first match. After identifying one entity's attribute, explicitly `grep` for the other entity names.
*   **Failure:** Question asks about cats' ages. Agent retrieves D22:29 for Luna but misses the second cat's age.
*   **Rule:** For "What is X and Y's [attribute]?", `grep` X, then `grep` Y. Output both turns.

**2. Activity Verb Expansion**
If the question asks about an "activity" with a pet or person (e.g., "What does Deborah do with her cats?"), and the first `grep` for the pet name yields a static noun (e.g., "card game about cats" in D27:12), perform a second `grep` for activity verbs.
*   **Rule:** `grep` for `run|walk|play|groom|feed` combined with the entity name.
*   **Target:** Prioritize D15:27 ("taking cats for a run") over D27:12 (game).

**3. Immediate Adjacency for Answers**
If you `grep` and find a **question** turn (e.g., D15:17), you MUST retrieve the 1-2 turns immediately following it. The answer is almost always in the next speaker's turn.
*   **Failure:** Agent retrieved D15:17 (Q) and D15:20 (Memory) but missed D15:18 (Answer: "fascinated by reptiles").
*   **Rule:** Include D[turn+1] and D[turn+2] in the evidence pool.

**4. Pronoun Antecedent Resolution**
If a retrieved turn contains a pronoun referring to an object/event (e.g., "My brother wrote it" in D27:30), you MUST include the preceding turn(s) (e.g., D27:29) that define the antecedent (e.g., "handwritten letter"), even if the preceding turn lacks the question keywords.
*   **Rule:** No isolated pronoun output. Context must be self-contained.

**5. Multimodal Metadata Preservation**
If a `grep` result contains `[image: ...]` metadata (e.g., `[image: a photo of a bookcase...]`), you MUST include that metadata string verbatim in the output excerpt.
*   **Failure:** Agent dropped the image tag for D23:15, losing the context needed to answer questions about the "photo".

## Do NOT emit
- `Answer:` prefix lines in retriever output.
- Isolated turns containing pronouns without their antecedent (e.g., omitting D27:29 when citing D27:30 "it").
- Output that omits `[image: ...]` tags present in the source turn.
- Evidence sets containing only one entity's data for a multi-entity question.