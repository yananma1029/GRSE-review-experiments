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