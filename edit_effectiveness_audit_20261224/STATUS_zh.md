# P0-C0 原始训练日志审计：状态（2026-12-24）

对应 `NEXT_STEPS_20261225_zh.md` 第一步。只读检查，未改动任何训练目录，没有使用 GPU。

## 范围

- **运行：** Qwen LoCoMo 三个子任务，即 multi-hop（c1）、temporal（c2）、single-hop（c4）；GRSE 和 MASkills 各 3 个运行，共 18 个，每个运行 5 轮。
- **运行来源：** 按 `paired_significance_tests_20261222/transitions_20261221/inputs/spec3.json` 中的标签 `lc/qwen/c[124]/(grse|mask)/[012]` 选取。原始目录在 `/media/Datacenter_storage/yanan/GRPOskill/experiments/`，002a 和 003a 都已挂载。
- **脚本：** `code/p0c0_audit.py`，md5 4ec07479aa7c7ec3333008087c2bc27b。在 003a 上运行，工作目录为 `/media/Datacenter_storage/yanan/grse_p0c0_audit_20261224`。
- **代码版本：** 运行目录里没有记录训练代码的版本或校验值。当前代码（`maskills/trainer/skill_evolution.py`）的日志格式与历史日志一致，但不能据此确认历史版本就是当前版本。

## 文件

| 文件 | 内容 |
|---|---|
| inventory.csv | 每个运行一行：各项日志是否齐全、配置中的 δ 和 n_val、config 与 train.log 的 md5 |
| candidates.csv | 每轮每个 agent 一行，共 180 个 agent-轮次：168 个实际候选（138 接受、30 拒绝），12 个未变化（2026-12-24 更正，原写 150）。字段见下方字段字典 |
| iterations.csv | 每轮一行：gate 基线、接受和拒绝的 agent、轮后在验证集（68/60/159 题）和测试集上的平均奖励、逐题验证奖励是否保存 |
| ablation_runs_with_gate_logs.csv | G=1、independent、w/o structure 的消融运行（LoCoMo 和 HotpotQA）。它们的 gate 日志格式相同，这里只列出，未分析 |

## 验证协议（从日志、配置和当前代码 `_validation_gate` 核对）

- **候选单位：** 每个 agent 的**整库**，而不是单个技能。一轮里同一个 agent 的 refine、induct、consolidate、prune 合在一起，作为一个候选。
- **gate：** 先用当前团队在验证题上评出 base。然后对每个改动了库的 agent，只把这一个 agent 换成候选库，其他 agent 保持原样，再评一次。若 `候选 ≥ base − δ`（δ=0.02），则接受。
- **独立验证：** 两个 agent 分别和同一个 base 比较（`mode: independent`），没有对两个都接受后的合并团队做 gate 评分。合并后的表现只能用轮后在全部验证题上的平均奖励来看。
- **gate 题集：**
  - GRSE：`n_val` 等于整个验证集（c1 68、c2 60、c4 159）。
  - MASkills：`n_val` 为 null，`eval_samples` 为 100，日志里没有写 gate 用了几道题。**MASkills 的 gate 题集未能确认。**
- **gate 的逐题输出：** 两种方法都没有保存。轮后验证与测试的逐题奖励都保存在 `metrics/training_curve.jsonl` 中。
- **候选正文：**
  - GRSE：`grpo/iter_*/updates.json` 保存了每轮的 `candidate_policies`（含被拒绝的库）、`operations`、`gate`（全精度分数和接受下限），以及 critic 汇总的 `gradients`（verdict、suggested_edit、utility_score）。
  - MASkills：只有每轮最终提交的 `checkpoints/iter_*`，没有保存被拒绝的候选正文。

## 脱敏样例

GRSE，c1 运行 0，第 2 轮，`updates.json` 中的 `gate` 字段：

```json
{"status": "active", "mode": "independent", "base_score": 0.5025,
 "per_agent": {"agent_1": {"changed": true, "accepted": false, "val_score": 0.4227, "acceptance_floor": 0.4825},
               "agent_2": {"changed": true, "accepted": true,  "val_score": 0.5118, "acceptance_floor": 0.4825}}}
```

MASkills，c1 运行 0，第 1 轮，`logs/train.log`：

```
[agent_1] refine=0 induct=1 consolidate=0 prune=0 -> 1 skills ACCEPTED (val 0.5197 vs base 0.4827)
[agent_2] refine=0 induct=1 consolidate=0 prune=0 -> 0 skills ROLLED-BACK (val 0.4542 vs base 0.4827)
```

## 字段字典（candidates.csv）

| 字段 | 含义 |
|---|---|
| n_refine / n_induct / n_consolidate / n_prune, ops | 该 agent 这一轮的操作次数和组合 |
| status | accepted / rejected / no_change（这一轮库没变） |
| cand_val, base_val, delta_val | gate 中候选团队分数、base 分数和二者之差 ΔV。MASkills 日志只保留 4 位小数 |
| tolerance | δ，均为 0.02 |
| accepted_within_tolerance_negative | 被接受但 ΔV < 0，即落在容差内的负增益 |
| lib_md5_before / after | 前一轮与这一轮提交后的库文件 md5（前 12 位） |
| candidate_text_saved | 候选库正文是否保存 |

## 缺失情况

- 所有 18 个运行都有 5 轮 gate 记录，accepted 和 rejected 的分数都齐全，缺失比例为 0。
- gate 逐题输出：两种方法均缺失。
- 合并团队的 gate 分数：两种方法均缺失。
- 候选正文：MASkills 缺失。
- MASkills gate 题集大小：未知。
- MASkills 的 `training_curve.jsonl` 每轮都写了两行完全相同的记录，脚本按轮去重；GRSE 没有这个问题。
- 代码版本：两种方法都没有记录。

## 初步描述（不是方法比较）

| 子任务 | 方法 | 改动的候选 | 接受 | 接受率 | 被接受但 ΔV<0 | ΔV 中位数 | 同一库重评差异 |
|---|---|---:|---:|---:|---:|---:|---:|
| multi-hop | GRSE | 30 | 22 | 0.73 | 4 | +0.005 | 0.019 |
| multi-hop | MASkills | 30 | 22 | 0.73 | 7 | +0.001 | 0.021 |
| temporal | GRSE | 21 | 17 | 0.81 | 7 | −0.005 | 0.007 |
| temporal | MASkills | 30 | 28 | 0.93 | 10 | +0.005 | 0.012 |
| single-hop | GRSE | 27 | 22 | 0.81 | 14 | −0.006 | 0.008 |
| single-hop | MASkills | 30 | 27 | 0.90 | 13 | −0.002 | 0.006 |

"同一库重评差异"：第 i 轮的 gate base 和第 i−1 轮的轮后验证分数，评的是同一个已提交的库，只是评了两次，表中取两者之差绝对值的均值。

- 这一项只在两次用的是同一批验证题时才有意义，GRSE 满足这一条件；MASkills 的 gate 题集未确认，它的这一列仅供参考。
- 在 multi-hop 上，这种重评差异约 0.019，与 δ 相当；temporal 和 single-hop 约 0.007–0.008，明显小于 δ。
- 局部敏感性：只把 gate 基线换成前一轮同库的分数、候选分数不变，GRSE 的接受决定分别改变 4/30、6/21、4/27。这只是局部检查，不能据此推断判断错误率（2026-12-24 更正，删除原"相当一部分来自评测噪声"的推论）。
- GRSE 在 temporal 有 9 个 agent-轮次没有提出改动，原因是 critic 没给出诊断或 optimizer 没有提出操作；MASkills 每轮两个 agent 都提出了改动。

## 有效输入核对（2026-12-24 补充）

- 被拒绝和未变化的 agent-轮次里，库文件的原始 md5 几乎都变了，但变化只来自 utility、invocations 等统计字段。
- 按实际注入 prompt 的内容（role.md 与按顺序的技能名称、描述、正文）计算有效输入哈希后，主实验 180 个和消融 180 个 agent-轮次中，"有效输入变化"与"候选被接受"完全一致，0 处例外。
- GRSE 系列运行中，被接受候选的保存正文与提交的库一致。
- 因此"本轮没有接受任何候选"的轮次是同一有效输入的重评。明细见 `ablation_audit/input_identity.csv`。

## 能支持的分析层级

1. **可以做（CPU，无需 GPU）：** 第二步里描述优化流程的统计，按运行汇总，再按任务、方法、agent 展示。
   - 提案率、接受率；
   - ΔV 分布；
   - 容差内负增益仍被接受的比例；
   - 接受后轮后验证分数下降的次数；
   - 轮后验证集和测试集的逐题翻转（相邻两轮已提交库之间）。
2. **只有 GRSE 能做：** 把被拒绝候选的正文与 critic 的 suggested_edit 对应起来，看哪些修改被拒绝。MASkills 没有候选正文，无法做对照。
3. **做不了：**
   - 单个技能的修改价值：候选是整库，一个候选里常常同时有多种操作；
   - 合并团队交互项 V11 − V10 − V01 + V00：缺少合并后的 gate 分数；
   - "哪种选择器更会挑技能"：两种方法没有共同的原库和候选池，各自的 gate 题集也不能确认相同。
   这些需要第三步 P0-C1 的共享候选实验，要用 GPU，尚未启动。

## 是否需要 GPU

第二步不需要。只有决定做 P0-C1 时才需要。
