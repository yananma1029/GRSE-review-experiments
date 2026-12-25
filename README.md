# GRSE review experiments (private)

> **Current ARR task** — [Controlled attribution, phase 1](ARR_CONTROL_PHASE1_zh.md). Build pairs, check inputs and export blind review materials. Stop before critic inference.
> [ICML 独立工作单](ICML_HANDOFF_PLAN_zh.md) 与 [ARR 既有分析](NEXT_STEPS_20261228_zh.md) 保留，本次不自动启动其他任务。

Private working repository for the experiments added in response to the reviews of the GRSE paper
(ARR January 2027 resubmission): code, launch scripts, raw outputs (trajectories included) and
summaries.  It exists so that the results can be analysed on another machine without access to the
servers.  **None of this goes into the public release repository GRSE-Skills**, which keeps only the
core code.

Start with [`HANDOFF_zh.md`](HANDOFF_zh.md) (context, status, decisions, next steps).  Server paths and
how to resume the runs: [`SERVER_GUIDE_zh.md`](SERVER_GUIDE_zh.md).  The review that motivates the
experiments: [`reference/GRSE_review_zh.md`](reference/GRSE_review_zh.md).

Each experiment folder name says what it tests, followed by the date it started.

| Folder | Question | Status |
|---|---|---|
| [`paired_significance_tests_20261222/`](paired_significance_tests_20261222/) | Are the GRSE − MASkills differences in the main tables robust? Paired bootstrap over questions, over LoCoMo conversations, and over runs + questions; per-run scores; win/tie/loss of the 3×3 run pairs. | Done |
| [`skill_utility_vs_deletion_effect_20261222/`](skill_utility_vs_deletion_effect_20261222/) | Does the utility a critic assigns to a skill agree with what happens when the skill is deleted? | [Analysis complete](skill_utility_vs_deletion_effect_20261222/analysis/README_zh.md) |
| [`planted_failure_attribution_20261223/`](planted_failure_attribution_20261223/) | When two agents produce the same wrong answer, can a critic tell which agent (and which skill) is responsible? Controlled faults are planted into one agent's skill library. | Exploratory development results available. Final set on hold |
| [`tools/`](tools/) | `export_run_outputs.py` packs the raw per-call files into this layout; `read_outputs.py` reads them back. | - |

## Code version

All experiments use the code of the GRSE-Skills release (bundle copy on the servers).  The scripts import the GRSE package under its
development name `GRPO` (identical code, renamed to `GRSE` for the release) and `maskills`.  Before
each run the copy of the code on every machine was checked by md5 against the reference copy
(141 Python files, identical).  Models: Qwen3.8-27B served by vLLM (thinking off), the same model as in
the paper's Qwen runs.

## Reading the outputs

Large outputs are gzipped JSON lines.  In Python:

```python
import sys; sys.path.insert(0, "tools")
from read_outputs import read_jsonl, load_trajectories
lib = "skill_utility_vs_deletion_effect_20261222/libraries/locomo-singlehop__grse-trained__run1__iter5"
credits = read_jsonl(f"{lib}/grse_critic_credits.jsonl.gz")
trajs = load_trajectories(f"{lib}/diagnosis_rollouts.jsonl.gz")   # full trajectories
```

Every LoCoMo trajectory embeds the whole conversation of its question (`task.session_meta`, about
140 KB, identical for all questions of a conversation).  To keep the files small it is stored once per
conversation in `shared/locomo_conversations.jsonl.gz` and replaced in the trajectory by
`{"see_shared": <sample_id>, "sha256": ...}`.  `load_trajectories` restores it and checks the hash; the
result is byte-identical (as sorted JSON) to the file the experiment saved.

`manifest.json` in each experiment lists every file with its md5, the row counts per library, and the
mapping from the short IDs used by the scripts to the readable folder names.

### What is not included

- Critic calls that failed on the client side (request timeout while the vLLM server was saturated).
  The scripts moved them to a quarantine folder and re-ran them with a longer timeout; only the re-run
  outputs are exported.  `manifest.json` gives the number of quarantined calls per library and
  `repair_log.jsonl` the re-run rounds.  JSON parse errors in a real critic answer are the critic's own
  output and are kept.
- vLLM server logs and per-machine worker logs (operational only).

---

## `paired_significance_tests_20261222/` — robustness of the main-table differences

Pure analysis of the evaluation outputs behind Tables 1–2; no new model calls.

- `code/paired.py` → `code/paired.json`: per-run test scores for both methods, GRSE − MASkills
  difference of the run means, 95% CI from a question-level paired bootstrap (10,000 resamples), a
  conversation-cluster bootstrap for LoCoMo, and per-conversation results.
- `code/check2.py` → `code/check2.json`: unrounded CIs, win/tie/loss over the 9 run pairs, and a CI that
  resamples runs as well as questions.
- Inputs: `transitions_20261221/inputs/{q3,qR}.json` (per-question F1 per run, written by `extract.py`
  from the run directories listed in `spec3.json` / `specR.json`) and the PhantomWiki evaluation files
  in `eval/` (gzipped; run `gunzip -rk eval` first).  Run `cd code && python paired.py && python check2.py`.

## `skill_utility_vs_deletion_effect_20261222/` — skill utility vs. deletion effect

**Libraries.** 48 skill libraries: LoCoMo multi-hop, temporal and single-hop, and PhantomWiki
× {trained by GRSE, trained by MASkills} × runs 1–3 × {iteration 2, iteration 5 (final)}.  Each is
the library saved by the training runs of the paper.

**Diagnosis (predicted utility).** On 50 training questions per benchmark, the library is run 4 times
with sampling plus once greedily.  Both critics read the same saved rollouts:
- GRSE critic (structured, group of the 4 sampled rollouts) → `grse_critic_credits.jsonl.gz`;
- MASkills critic (one trajectory at a time, its own runtime patches) on each of the 5 rollouts →
  `maskills_critic_credits.jsonl.gz`.

Each credit has `agent`, `skill_id`, `contribution` and `utility_delta`.

**Deletion (measured effect).** On 100 test questions: the full library 4 times, and the library
without each single skill 2 times, in shuffled order → `deletion_eval.jsonl.gz` (`condition` is
`full` or `<agent>__<skill_id>`, plus `reward` and `answer`).  The deletion effect of a skill is the
mean reward of the full library minus the mean reward without the skill (positive = helpful).

**Per library folder** (`libraries/<benchmark>__<method>-trained__run<r>__iter<i>/`):
`skill_library/agent_*/` (role, skills; `skill_library.json` holds the training utility of each
skill), `diagnosis_rollouts.jsonl.gz`, `grse_critic_credits.jsonl.gz`,
`maskills_critic_credits.jsonl.gz`, `deletion_eval.jsonl.gz`, `timing.jsonl`.
`questions/<benchmark>.json.gz` holds the diagnosis (`diag`) and test (`eval`) questions (seed 20261222).

**Code.** `code/p0b.py` (phases `rollouts`, `grse_credit`, `mask_credit`, `delete`, and `repair`),
`p0b_server.bash` / `p0b_worker.bash` (two 2×A6000 machines, two servers each),
`p0b_cluster.sbatch` / `p0b_cluster2.sbatch` (one A100 per task), `p0b_repair.bash`, `scan_to.py`
(counts failed calls).

## `planted_failure_attribution_20261223/` — which agent is responsible?

Design: [`design.md`](planted_failure_attribution_20261223/design.md).  LoCoMo single-hop, test
conversations only (development set: conv-30 and conv-44, 40 questions; final set: four other
conversations, 150 questions).  One library per condition, same base library:

| Condition | Planted fault | Responsible |
|---|---|---|
| C0 | none | no edit |
| F1 | Agent 1 skill that narrows retrieval | Agent 1 |
| F2 | Agent 1 skill that drops evidence from the handoff | Agent 1 |
| F3 | Agent 2 skill that makes it decline without verbatim evidence | Agent 2 |
| T | the search tool returns an error | no edit |
| F1F3 | F1 and F3 together | both |

Per question and condition: 4 sampled rollouts and 1 greedy rollout (`<split>/rollouts/<condition>.jsonl.gz`).
Critics on the same frozen rollouts (`<split>/critics/<critic>.jsonl.gz`): `maskills_single`
(greedy trajectory), `independent` (MASkills on each of the 4 rollouts), `grse_wo` (group critic
without the structured failure form), `grse`, and `grse_masked` (GRSE with Agent 1's handoff hidden).
Whether a fault was actually triggered is checked automatically from the gold evidence turns; the
report gives results on all samples and on triggered, symptom-matched pairs.

**Code.** `code/p0a.py` (`prep`, `rollouts`, `critics`, `report`), `p0a_dev.bash`, `p0a_dev2.bash`
(critics restarted with a longer client timeout), `p0a_quarantine.py`.
