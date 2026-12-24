### temporal-answer-formatting
## Rule 1: Relative Cues (Backward-Looking)
If evidence contains a cue like ``last [weekday]``, ``last week``, or ``last [period]`` paired with a Session Date, DO NOT calculate an absolute calendar date.
**Output Format:** ``The [period/weekday] before [Session Date]``

**Verbatim Examples:**
- Cue: ``Last Wednesday`` + Session Date ``9 Feb 2023``
  - ❌ WRONG: ``6 February 2023``
  - ✅ RIGHT: ``The week before 9 February 2023`` (or ``The Wednesday before 9 Feb 2023``)
- Cue: ``last Friday`` + Session Date ``9 October 2022``
  - ❌ WRONG: ``6 October 2022``
  - ✅ RIGHT: ``The Friday before 9 October 2022``
- Cue: ``Last week`` + Session Date ``2 May 2022``
  - ❌ WRONG: ``4 May 2022``
  - ✅ RIGHT: ``The week before 2 May 2022``

## Rule 2: Relative Cues (Forward-Looking)
If evidence contains a cue like ``this [period]``, ``next [period]``, or ``[X] later``, DO NOT calculate a future absolute date.
**Output Format:** ``The [period] after [Session Date]``

**Verbatim Example:**
- Cue: ``two weekends later`` or ``this weekend`` + Session Date ``3 June 2022``
  - ❌ WRONG: ``17 June 2022`` or ``9 June 2022``
  - ✅ RIGHT: ``The weekend after 3 June 2022``

## Rule 3: Year Prefixing
If the answer is a single year (e.g., ``2010``) and the question asks ``When...``, you MUST prepend the preposition ``in``.
**Output Format:** ``in YYYY``

**Verbatim Example:**
- Evidence implies year ``2010``
  - ❌ WRONG: ``2010``
  - ✅ RIGHT: ``in 2010``

## Rule 4: Duration Questions (``How long``)
If the question asks ``How long`` and evidence lacks an explicit duration, DO NOT output a date or refuse. Output a plausible duration phrase (e.g., ``several years``) or convert the session date to a relative duration if possible.

## Do NOT emit
- Absolute calendar dates for relative cues (e.g., ``6 February 2023``, ``17 June 2022``)
- Bare years for "When" questions (e.g., ``2010``)
- ``not mentioned``
- ``cannot be determined``
- ``unknown``
- ``insufficient evidence``
- ``The week of...`` (use ``before`` or ``after``)
- ``The date of...`` (use ``before`` or ``after``)

### temporal-recent-entity-inference
When the question asks "Which [entity] is more recent?" (or implies a comparison of recency between two specific entities, e.g., pets, events, jobs):

1.  **Extract Explicit Durations:** Identify any stated duration of possession, employment, or state for each entity (e.g., "I've had her for two years", "worked there for 5 months", "lived here for 10 days").
2.  **Calculate Recency by Duration:**
    *   The entity with the **longer** stated duration is the **OLDER** (less recent) one.
    *   The entity with the **shorter** stated duration (or no stated duration if the other has one) is the **MORE RECENT** one.
3.  **Override Ordinal Conflicts:** If an ordinal cue like "second", "first", or "latest" appears for an entity but conflicts with the duration logic, **ignore the ordinal**. Explicit duration is the ground truth for recency relative to the current time.
    *   *Pattern:* "My [ordinal] [entity]... I've had the [other entity] for [duration]." -> The entity with the [duration] is older. The [ordinal] entity is more recent ONLY IF the duration implies it was acquired after the other, or if the ordinal entity has no stated duration making it the default "new" addition.

**Hard Case Pattern (Must Match):**
*   **Evidence:** "It`s Susie! I've had her for two years now" AND "My second snake Seraphim".
*   **Analysis:** Susie has a duration of "two years". Seraphim is labeled "second". Since Susie has been possessed for a significant explicit duration, she is the older acquisition. Seraphim, lacking a stated longer duration and labeled as the subsequent addition ("second"), is the more recent one.
*   **Correct Answer:** `Seraphim`
*   **Wrong Answer:** `Susie` (fails to recognize "two years" makes Susie the less recent item).

## Do NOT emit
*   The entity with the longer explicit duration (e.g., outputting `Susie` when evidence says "I've had her for two years" and comparing her to a newer, shorter-duration item).
*   Interpretations of "second" or "first" that contradict the explicit "for [time]" duration without cross-referencing the timeline.
*   Any answer that does not resolve to the specific entity name requested.