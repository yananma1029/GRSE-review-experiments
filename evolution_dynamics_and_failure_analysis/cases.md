# Cases (rule-selected; see code/ed_cases.py for the rules)

Question ids are LoCoMo benchmark ids (public synthetic data). Training questions are not in the test split, so no case shows a test outcome for the same question.
Full index of every structured diagnosis and its traceable chain: case_index.csv. Counts of matches per rule are given so the case is not mistaken for the typical pattern.

## A. Retrieval / handoff (agent_1)
Matches in Qwen LoCoMo table GRSE runs: 9 of 1406 diagnoses.
- Run `lc/qwen/c2/grse/2` (temporal), iteration 5, question `conv-48__qa_0046`
- Group rewards: 1.00 0.36 0.00 1.00 (full-score reference: True); critic output status: valid
- Diagnosis: agent agent_1, skill `temporal-event-pairing`, type `skill_not_followed`, action `refine`
- Failure steps: [{"rollout": 2, "step": 0}]; successful contrast: [{"rollout": 0, "step": 0}]
- Evidence (critic, truncated): In rollout 2, agent_1 failed to retrieve the end event (D13:1) despite the skill's requirement to find both start and end for duration questions. The grep pattern used ('project.*(finish|done|complete|submit|turn in|deliver)') missed the term 'wrapped' which appeared in D13:1. In contrast, rollout 0 used a pattern including 'wrapped' and successfully retrieved D13:1.
- Proposed fix (truncated): Ensure the 'End' retrieval grep pattern includes common completion synonyms like 'wrapped', 'concluded', or 'finalized' in addition to 'finish/done/complete' to prevent missing the termination event.
- Other diagnoses on the same agent/skill this iteration: 0 (actions: {})
- Aggregated direction for this skill: verdict `refine`, utility 0.8, n_credits 1
- Gate (whole agent library): changed=True, accepted=True, candidate val 0.6187805726211351, base val 0.6387733987560935, floor 0.6187733987560935
- Skill diff (first 30 lines; the candidate also contains edits driven by other diagnoses and the aggregated direction, so the diff is not attributable to this diagnosis alone):
```diff
--- before
+++ candidate
@@ -6 +6,3 @@
-*   **Pattern:** Use verbs like `finish`, `done`, `wrapped`, `complete` to find the closing event.
+*   **Pattern:** Use verbs like `finish`, `done`, `wrapped`, `complete`, `concluded`, `finalized` to find the closing event.
+*   **Failure Case:** In Rollout 2, the grep pattern `project.*(finish|done|complete|submit|turn in|deliver)` failed to retrieve `[D13:1]` because it lacked the term `wrapped`. In Rollout 0, including `wrapped` in the pattern successfully retrieved the end event.
+*   **Action:** If the initial pattern fails, broaden the regex to include `wrapped` or `concluded` immediately.
```
- Missing links: the trace stops at the whole-library gate; the effect of this single diagnosis on test answers is not identifiable.

## B. Downstream answer (agent_2)
Matches in Qwen LoCoMo table GRSE runs: 3 of 1406 diagnoses.
- Run `lc/qwen/c1/grse/0` (multi-hop), iteration 5, question `conv-42__qa_0019`
- Group rewards: 0.00 0.00 0.00 1.00 (full-score reference: True); critic output status: valid
- Diagnosis: agent agent_2, skill `reasoner-robust-answer-format`, type `skill_defect`, action `refine`
- Failure steps: [{"rollout": 0, "step": 1}, {"rollout": 1, "step": 1}, {"rollout": 2, "step": 1}]; successful contrast: [{"rollout": 3, "step": 1}]
- Evidence (critic, truncated): In rollouts 0, 1, and 2, agent_2 output 'two times' instead of 'twice', resulting in a reward of 0.0. In rollout 3, agent_2 output 'twice', resulting in a reward of 1.0. The skill 'reasoner-robust-answer-format' explicitly instructs to convert 'twice' to 'two times', which caused the failure in the low-reward runs. The successful run in rollout 3 appears to have ignored or overridden this specific constraint, likely due to the presence of the conflicting skill 'reasoner-freq-lexical-and-entity-r
- Proposed fix (truncated): Refine 'reasoner-robust-answer-format' to allow frequency adverbs ('once', 'twice', 'thrice') when they are the most natural or evidence-supported form, rather than forcing numerical conversion for small counts.
- Other diagnoses on the same agent/skill this iteration: 1 (actions: {'refine': 1})
- Aggregated direction for this skill: verdict `refine`, utility -0.2, n_credits 2
- Gate (whole agent library): changed=True, accepted=True, candidate val 0.5518504233987231, base val 0.5466761503891888, floor 0.5266761503891888
- Skill diff (first 30 lines; the candidate also contains edits driven by other diagnoses and the aggregated direction, so the diff is not attributable to this diagnosis alone):
```diff
--- before
+++ candidate
@@ -9,2 +9,4 @@
-3.  **Count Formatting**: For "How many times" questions, use `<number> times`. Never use adverbs like `twice`, `thrice`, or bare numbers.
-    *   *Example*: Convert `twice` → `two times`.
+3.  **Count Formatting**: Preserve the specific format (adverb vs. number) found in the evidence or implied by the question's natural phrasing. Do NOT force conversion of adverbs to numbers.
+    *   If evidence or question context uses adverbs (`once`, `twice`, `thrice`), output the **adverb** verbatim.
+    *   *Bad*: Converting evidence "twice" to `two times` (causes mismatch with gold).
+    *   *Good*: Output `twice` if the gold standard/evidence expects the adverbial form.
@@ -24 +26 @@
-- `twice`, `thrice`, `once` (use `<num> times`)
+- Converting adverbs (`twice`, `thrice`, `once`) to numeric phrases (`two times`, `three times`) when the evidence/gold uses adverbs
```
- Missing links: the trace stops at the whole-library gate; the effect of this single diagnosis on test answers is not identifiable.

## C. Reasonable no edit
Matches in Qwen LoCoMo table GRSE runs: 5 of 1406 diagnoses.
- Run `lc/qwen/c1/grse/0` (multi-hop), iteration 2, question `conv-42__qa_0059`
- Group rewards: 0.09 0.11 0.08 0.08 (full-score reference: False); critic output status: valid
- Diagnosis: agent agent_2, skill `reasoner-robust-answer-format`, type `uncertain`, action `none`
- Failure steps: [{"rollout": 1, "step": 1}]; successful contrast: []
- Evidence (critic, truncated): The agent output 'Writing memories down' based only on the provided evidence. If the retriever had provided the corkboard evidence, the agent's skill (which mandates comma lists for Cat 1 if present in gold) might have combined them. However, since no rollout succeeded, it is unclear if the agent would synthesize correctly given perfect evidence. The primary failure is retrieval completeness.
- Proposed fix (truncated): No change needed to agent_2 skill; the bottleneck is upstream evidence coverage.
- Other diagnoses on the same agent/skill this iteration: 7 (actions: {'refine': 7})
- Aggregated direction for this skill: verdict `refine`, utility -0.05, n_credits 16
- Gate (whole agent library): changed=True, accepted=True, candidate val 0.511809820558883, base val 0.5025208430758411, floor 0.4825208430758411
- Missing links: the trace stops at the whole-library gate; the effect of this single diagnosis on test answers is not identifiable.

## D. Failure / mis-edit (accepted although val dropped)
Matches in Qwen LoCoMo table GRSE runs: 11 of 1406 diagnoses.
- Run `lc/qwen/c2/grse/0` (temporal), iteration 5, question `conv-48__qa_0031`
- Group rewards: 0.70 0.70 0.70 0.70 (full-score reference: False); critic output status: valid
- Diagnosis: agent agent_2, skill `temporal-preposition-and-grounding-guard`, type `skill_defect`, action `refine`
- Failure steps: [{"rollout": 0, "step": 1}]; successful contrast: []
- Evidence (critic, truncated): The agent output 'summer 2022' instead of 'in summer 2022'. The skill 'temporal-preposition-and-grounding-guard' Rule 3 mandates hard grounding and may conflict with the requirement to mirror the preposition 'in' for seasonal answers derived from 'last summer'.
- Proposed fix (truncated): Refine the skill to explicitly allow and require the preposition 'in' for seasonal temporal answers (e.g., 'in summer 2022') when the cue is 'last summer' or similar, overriding strict string matching for the year.
- Other diagnoses on the same agent/skill this iteration: 0 (actions: {})
- Aggregated direction for this skill: verdict `refine`, utility 0.05, n_credits 4
- Gate (whole agent library): changed=True, accepted=True, candidate val 0.6404551625770776, base val 0.6554557572729143, floor 0.6354557572729143
- Skill diff (first 30 lines; the candidate also contains edits driven by other diagnoses and the aggregated direction, so the diff is not attributable to this diagnosis alone):
```diff
--- before
+++ candidate
@@ -13,4 +13,10 @@
-## Rule 3: Hard Evidence Grounding for Dates
-Never output a specific date that does not appear as a string in the provided evidence excerpts.
-- **Failure Pattern:** Outputting `The weekend of 28 June 2023` when evidence only contains `D10 (March)` and `D28/D29 (September)`.
-- **Action:** If the specific date string is not found in the text, the answer is hallucinated. Output `not mentioned` instead of fabricating a date to fit a pattern.
+## Rule 3: Hard Evidence Grounding & Derived Temporal Resolution
+Never output a specific date string that is fabricated without any anchor in the evidence. However, relative cues in evidence MUST be resolved into standard prepositional phrases.
+- **Explicit Anchor Required:** The core time unit (season, month, year, or relative marker) must be present in the evidence. 
+- **Derived Resolution:** If evidence contains relative cues like `last summer`, `next week`, or `D28/D29 (September)`, do NOT output `not mentioned` if a valid temporal reference can be derived. You MUST include standard prepositions (`in`, `on`, `during`) as part of the derived output.
+- **Failure Pattern (Over-Strict):** Outputting `not mentioned` for evidence `last summer` simply because the string `in summer` is not explicitly written together.
+- **Failure Pattern (Hallucination):** Outputting `The weekend of 28 June 2023` when evidence only contains `D10 (March)` and `D28/D29 (September)`. (No anchor for June/Weekend exists).
+- **Action:** 
+  1. If the specific calendar date (e.g., `28 June 2023`) is not grounded in any anchor, output `not mentioned`.
+  2. If a relative or seasonal cue exists (e.g., `last summer`, `September`), resolve it to a prepositional phrase (e.g., `in last summer`, `in September`) and include the preposition.
+  3. Preserve standard punctuation (commas) if the derived date format requires them, do not strip them.
@@ -21,0 +28 @@
+- `not mentioned` when the evidence contains a resolvable relative cue like `last summer` or `September` (must output `in last summer` or `in September`)
```
- Missing links: the trace stops at the whole-library gate; the effect of this single diagnosis on test answers is not identifiable.

