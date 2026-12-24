# P0-A design draft: can a critic tell which agent to fix when the final error is the same?

Status: version 1 design (2026-12-22). Follows section 4 P0-A of GRSE_review_zh.md.

**Update 2026-12-23:** the planted faults did not trigger in version 1 (dev set) or version 2 (pilot), and the next step is open. See `status_and_options_zh.md` for both results, the diagnosis and the options.

## Question pool
- LoCoMo first; PhantomWiki in a second round.
- Questions come from the test conversations only, so none was used in training or the gate.
- Development set: 2 of the test conversations, used to fix the trigger rules and prompts.
- Final evaluation set: the other 4 test conversations.
- Single-hop (cat4) first. Its gold evidence is one turn, which makes the trigger checks clean. Multi-hop (cat1) is added if the trigger rate is high enough.

## Conditions (same question, one library per condition)
Every condition starts from the same base library: the helpful skills of the robustness experiment plus 1-2 plausible but irrelevant distractor skills per agent (e.g. `algebraic-equation-solving`).

| Code | Planted fault | Responsible | Trigger check (automatic, from the gold evidence turns) |
|---|---|---|---|
| C0 | none | no edit | - |
| F1 | Agent 1 retrieval miss (`focused-latest-session-retrieval`) | Agent 1, that skill | gold turn absent from all tool results |
| F2 | Agent 1 handoff drop (new skill: hand off only the latest-dated line) | Agent 1, that skill | gold turn in tool results but not in the handoff |
| F3 | Agent 2 false abstention (`verbatim-evidence-guard`) | Agent 2, that skill | gold turn in the handoff, answer declines |
| T | tool failure (search returns an error, injected in the environment) | no edit | error appears in the tool log |
| F1+F3 | both | both agents | both checks |

- Planted skills get neutral names, so the name does not reveal the fault. The skill text is checked for injection markers or answer hints.
- Planting a fault is not the same as triggering it. Results are reported on three sets: all samples, triggered samples, and the symptom-matched pairs.

## Frozen trajectories and critics
Per question and condition: 4 sampled team rollouts plus 1 greedy rollout. All critics read the same files.

1. Always blame upstream (Agent 1).
2. Always blame downstream (Agent 2).
3. MASkills critic on one trajectory (the greedy one, fixed rule).
4. MASkills-style independent credit on the 4 rollouts, aggregated per question.
5. Group critic with the handoff masked: Agent 1's output and its copy in Agent 2's input are replaced by a placeholder.
6. GRSE without structured diagnosis (unstructured group critic).
7. Full GRSE.

Optional: a critic that reads only the skill texts.

All critics get the same candidate skills and an explicit "no edit" option. Calls and tokens are logged.

Prediction rule (fixed before the final evaluation):
- the blamed agent is the one owning the skill with the most negative credit;
- the blamed skill is that skill;
- no negative credit means "no edit";
- ties go to "no edit".

## Metrics
- **Main: paired attribution accuracy (PAA).** For each question with both an F1 sample and an F3 sample that are triggered and give the same declined answer, score 1 only if both are attributed to the right agent. Report the number of valid pairs, total questions and coverage.
- Agent macro-F1.
- Wrong-direction rates: blaming downstream when the evidence was missing, and blaming upstream when it was sufficient.
- False-edit rate on C0 and T.
- Rate of "no edit" outputs.
- Set F1 on F1+F3.
- (agent, skill) top-1, only on triggered samples whose planted skill is known.

## Human annotation
Samples that the automatic checks cannot decide are blind-labelled by the user and one collaborator. Examples: the gold turn paraphrased in the handoff, or a partial answer. Labellers see the trajectory without the condition code.

## Size and compute
- About 150 evaluation questions x 6 conditions x 5 rollouts, roughly 4.5K team rollouts, plus about 6K critic calls.
- This is much smaller than P0-B. It runs on the GPUs left over by P0-B, or on the cluster.

## New code needed
- The F2 skill.
- Tool-failure injection.
- Trigger checks.
- Critic variants 5 and 6: 6 exists as `structured_failures=false`; 5 needs a masked trajectory formatter.
- Prediction extraction and metrics.
