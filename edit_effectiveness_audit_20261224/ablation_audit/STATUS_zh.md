# P0-C0 消融运行日志审计（2026-12-24）

对应 `NEXT_STEPS_20261226_zh.md` 第 5 节。本次只读、只用 CPU，没有运行模型，没有改动任何训练目录，也没有修改论文。

## 范围与身份核对

| 设置 | 子任务 | 运行 | 位置 |
|---|---|---|---|
| GRSE（主实验） | multi-hop、temporal、single-hop | 各 3 个 | 003a，按 spec3.json 选取 |
| MASkills（主实验） | 同上 | 各 3 个 | 003a，按 spec3.json 选取 |
| G=1 | multi-hop、temporal、single-hop | 各 s42–44 | 003a `grpo_rebuttal_cat{1,2,4}_g1_s4*` |
| G=4 independent | multi-hop | s42–44 | 003a `grpo_rebuttal_cat1_indep_s4*` |
| G=4 independent | temporal、single-hop | 各 s42–44 | rohpc `grse_p1_bundle/experiments/grpo/runs/grpo_rebuttal_cat{2,4}_indep_s4*`（Slurm 4695028） |

**和论文的对应关系：** 按 `grse_p1_bundle/logs/paper_provenance_20261207.md` 核对：
- 消融表中 G=1 一行来自 `grpo_rebuttal_cat{1-4}_g1_s{42,43,44}`；
- "G=4, independent credit" 一行，multi-hop 来自 `cat1_indep_s42-44`，temporal 到 single-hop 来自 `cat{2,3,4}_indep_s42-44`（p19indep）。
上表的运行与这些记录一致。

**未纳入的运行：**
- **open-domain（cat3）：** 含不同的 prompt，并且有多组运行，没有和其他子任务混在一起。
- **HotpotQA：** 暂缓。
- **LoCoMo multi-hop、temporal、single-hop 的 w/o structure：** 原始路径没有找到明确记录。消融清单里的 `_wo_` 只有 `cat3_short`。provenance 只记了 single-hop robustness 设置下的 w/o 运行（`grpo_locomo_cat4_robust_s42` 等），它不是主设置，所以这一项记为缺失。

**配置核对：** 与同一子任务的 3 个 GRSE 主运行逐项比较 `config.json` 和 `grpo/options.json`，忽略种子、服务地址和路径。见 `inventory.csv` 的 `config_diff_vs_grse` 列。
- G=1：只差 `rollouts_per_question=1`、`single_rollout=True`。
- multi-hop independent：只差 `independent_rollouts=True`。
- temporal 和 single-hop 的 independent：12 月 8 日用较新的代码运行。除了 `independent_rollouts=True`，还多了 4 个新增选项：`abstention_anchor='current'`、`diagnosis='v1'`、`remove_min_support=2`、`verify_removals=False`。这些选项是否与旧代码的默认行为等价，从配置里看不出来，**记为未确认**。
- actor 模型、G 以外的采样设置、gate 容差、`n_val`、技能库上限这些项，与主运行一致。
- 所有运行都没有记录代码版本。

## gate 记录来源与缺失

- 所有 GRSE 系列运行（主实验、G=1、independent），每轮两个 agent 的 gate 都来自 `grpo/iter_*/updates.json` 的 `gate.per_agent`，包括 `changed=false` 的 agent。共 300 个 agent-轮次，`missing=0`。
- 日志 gate 行少于 10 的运行，是因为没有改动的 agent 不写日志行。在 updates.json 里，这些 agent 都有 `changed=false` 的记录，没有被当成缺失或未提案。
- MASkills 没有 updates.json，从 train.log 读取，60 个 agent-轮次都能读到，`missing=0`。
- **MASkills 的 gate 题集：** 配置里 `n_val` 为 null，但 `n_val` 是运行时从命令行参数设置的。`experiments/ckpt_locomo_percat_cat1_multihop/metrics_summary.json` 中 `n_val=68`，日志里也有"Evaluating on 68 validation tasks"。按当前代码，gate 和轮后验证读的是同一个 `config.n_val`。因此推断 MASkills 的 gate 也用全部 68 道验证题。不过：
  - `metrics_summary.json` 每次运行都会被覆盖，只保留最近一次；
  - 历史代码版本未知。
  所以这一项标为**推断，非直接记录**。temporal 和 single-hop 没有单独核实。

## 有效输入核对（input_identity.csv）

- 有效输入哈希 = role.md 加上每个技能按顺序的名称、描述和正文，也就是 `render_skill_library()` 注入 prompt 的字段，不含 utility、invocations、provenance。
- 360 个 agent-轮次中，"有效输入变化"与"候选被接受"完全一致，0 处例外。
- 被拒绝或未变化的 agent-轮次里，原始文件 md5 大多变了，但变化只来自统计字段。
- GRSE 系列中，被接受候选在 updates.json 里保存的正文，与提交的库一致。
- 所以"本轮没有接受任何候选"的轮次，是同一有效输入的重评。
- MASkills 的 `training_curve.jsonl` 每轮重复写两行，内容相同，按轮去重。

## 结果（summary_by_setting_task.csv；逐运行见 summary_by_run.csv）

不同子任务之间不合并。各列含义：
- **提案：** 有改动的 agent-轮次 / 全部 agent-轮次。
- **基线替换后改变的决定：** 只把 gate 基线换成前一轮同库的轮后分数，接受或拒绝结论改变的次数。这是局部敏感性检查。
- **I：** 两个 agent 都被接受的轮次中，交互项 V11 − V10 − V01 + V00。
- **翻转：** 测试集上，相邻两轮已提交库之间（第 1→5 轮），每 100 题中由正确变成错误或拒答的次数（改坏），以及由错误或拒答变成正确的次数（改好）。

| 子任务 | 设置 | 提案 | 接受率（逐运行） | 被接受但 ΔV<0 | 基线重评差 | 基线替换后改变的决定 | 双接受 | I 均值（负/总） | 测试翻转 改坏/改好：库有变化 | 库没变 |
|---|---|---|---|---|---:|---|---:|---|---|---|
| multi-hop | GRSE | 30/30 | 0.80, 0.70, 0.70 | 4/22 | 0.019 | 4/30 | 9 | −0.031（9/9） | 6.2/6.9 | 2.6/2.9 |
| multi-hop | G=1 | 25/30 | 0.25, 0.89, 0.75 | 7/16 | 0.010 | 2/25 | 5 | −0.010（3/5） | 6.3/5.6 | 3.5/4.2 |
| multi-hop | independent | 30/30 | 0.90, 0.50, 0.70 | 6/21 | 0.013 | 2/30 | 7 | −0.012（5/7） | 6.6/6.1 | 3.2/1.9 |
| multi-hop | MASkills | 30/30 | 0.60, 0.80, 0.80 | 7/22 | 0.021 | 3/30 | 8 | −0.007（6/8） | 7.0/5.9 | 5.8/3.2 |
| temporal | GRSE | 21/30 | 0.88, 0.50, 1.00 | 7/17 | 0.008 | 6/21 | 5 | −0.005（3/5） | 3.2/4.0 | 1.5/2.4 |
| temporal | G=1 | 25/30 | 0.71, 0.50, 0.80 | 5/17 | 0.010 | 3/25 | 6 | −0.016（5/6） | 2.5/3.2 | 0.6/0.7 |
| temporal | independent | 30/30 | 0.90, 0.80, 0.90 | 9/26 | 0.011 | 4/30 | 11 | −0.002（6/11） | 2.7/2.7 | — |
| temporal | MASkills | 30/30 | 0.80, 1.00, 1.00 | 10/28 | 0.012 | 6/30 | 14 | −0.007（9/14） | 2.7/2.9 | 1.7/2.8 |
| single-hop | GRSE | 27/30 | 0.90, 0.50, 1.00 | 14/22 | 0.008 | 4/27 | 9 | +0.002（4/9） | 4.4/4.3 | 1.4/1.4 |
| single-hop | G=1 | 26/30 | 0.67, 0.75, 0.89 | 6/20 | 0.004 | 2/26 | 8 | −0.001（6/8） | 4.5/4.2 | 1.8/2.2 |
| single-hop | independent | 29/30 | 0.80, 1.00, 1.00 | 8/27 | 0.007 | 2/29 | 12 | +0.000（9/12） | 4.6/4.4 | — |
| single-hop | MASkills | 30/30 | 0.90, 0.80, 1.00 | 13/27 | 0.006 | 3/30 | 12 | −0.004（6/12） | 5.2/4.8 | — |

**注意事项：**
- **"库没变"一列：** 对照轮次少（1–4 次），也不是与有接受的轮次随机配对，只用来说明重评本身也会造成翻转，不能用来扣除噪声。"—"表示没有这类轮次。
- **MASkills 的 I：** 依赖上面推断出的 gate 题集。
- **temporal 和 single-hop 的 independent：** 使用了较新的代码选项，见上文配置核对。
- **样本是否独立：** 同一运行的各轮共享训练历史和验证题，不是独立样本，不做显著性检验。

## 观察（只描述流程，不做因果比较）

- **各设置大体相近：** 4 种设置的接受率、被接受但 ΔV<0 的比例和基线替换敏感性都在相近范围，没有哪个设置在所有子任务上一致不同。
- **G=1 提案较少：** 在 multi-hop 和 temporal 上，G=1 的未提案次数比 independent 多（5/30 对 0/30），和 GRSE 在 temporal 上类似（9/30）。原因来自 critic 和 optimizer 没有给出诊断或操作，本审计没有区分具体是哪一个。
- **交互项为负并非 GRSE 独有：** 在 multi-hop 上，各设置的交互项多数为负：GRSE 9/9，G=1 3/5，independent 5/7，MASkills 6/8。GRSE 的均值最负（−0.031），但各设置都存在双接受的选择偏差（两个候选都必须高于同一基线减容差），所以负的交互项不能解释为两个 agent 相互伤害，也不能解释为 GRSE 特有的问题。
- **翻转幅度相近：** 各设置每轮的改坏和改好次数相近，净变化接近 0。
- **不能解读为方法差异：** 不同设置的训练在第一轮后就各自分叉，候选池和起点库都不同。以上差异只能描述为"更新路径不同"，不能解释为同一候选池上的选择差异。

## 未完成或缺失

- LoCoMo multi-hop、temporal、single-hop 的 w/o structure 运行：没有找到。
- temporal 和 single-hop 的 independent 用了较新的代码选项，是否与旧默认行为等价：未确认。
- MASkills 的 gate 题集：推断，非直接记录。
- 代码版本：所有运行都没有记录。
- 交付后暂停，没有启动 GPU。

## 文件

| 文件 | 内容 |
|---|---|
| inventory.csv | 36 个运行：gate 来源计数、配置关键项、`config_diff_vs_grse`、config 和 train.log 的 md5 |
| candidates.csv | 360 个 agent-轮次：状态、候选分数、基线分数、ΔV、操作、候选有效哈希 |
| iterations.csv | 180 轮：gate 基线、接受的 agent、轮后验证和测试分数、交互项、基线替换后改变的决定 |
| input_identity.csv | 原始哈希和有效哈希的前后对比，以及与是否接受的一致性 |
| summary_by_run.csv / summary_by_setting_task.csv | 逐运行汇总，以及按设置 × 子任务的汇总 |
| per_question_states_ablation.json | 消融运行每轮的逐题 reward、F1 和是否拒答 |
| code/ | `p0c0_audit2.py`（md5 b88ea12f）、`p0c0_ablation_summary.py`（6b199c61）、`p0c0_extract.py`（277ec52c）、运行清单 |
