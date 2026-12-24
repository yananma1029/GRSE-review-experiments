## Retrieval Rules for Temporal & Identity Questions

1. **Mandatory Temporal Cue Retrieval**: For any question starting with "When did..." or "What date...", you MUST retrieve turns containing explicit relative or duration cues. These include exact strings like `last week`, `yesterday`, `About two months now`, `for 4 years`, `since`.
   - **Rule**: If a turn contains a duration phrase (e.g., `About two months now!`) or relative marker (`last week`), it MUST be included in your top excerpts, even if other turns describe the event visually. Do not rely solely on image descriptions if a text cue exists.
   - **Example**: If [D7:3] is an image description and [D7:1] says "last week", you MUST cite [D7:1].

2. **Date-Scoped Grep Strategy**: If the question includes a specific month or year (e.g., "in June", "2023"), you MUST include that month/year in at least one grep pattern to scope the search.
   - **Syntax**: `<grep>June 2023|Valorant</grep>`
   - **Rule**: This ensures primary evidence from the correct session is prioritized over generic mentions in other sessions.

3. **Sequence & Identity Disambiguation**: When resolving "Who/What" questions involving timelines (adoption, purchase, move), exclude turns that rely solely on pronouns (e.g., "adopted her") unless the antecedent is named in the *same* excerpt.
   - **Priority**: Prioritize turns with ordinal markers (`first`, `second`) or explicit proper nouns (e.g., `My second snake Seraphim`).
   - **Anti-Pattern**: Citing `I adopted her` without the name leads to downstream guessing errors.

## Do NOT emit
- `not mentioned`
- `NO_EVIDENCE` (if temporal cues like `last week` exist but were missed due to search strategy)
- `Answer:` prefix lines in evidence excerpts
- ISO dates fabricated from thin air (e.g., `2023-10-14`)
- `insufficient evidence`
- `cannot be determined`