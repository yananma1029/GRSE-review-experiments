# 演化曲线与结构化失败分析（按 NEXT_STEPS_20261227 执行）

2026-12-24，rohpc Claude。只读已有日志，CPU 完成，未启动模型、未补跑、未改训练目录或论文。所有曲线和比较都是事后探索；论文主表仍固定第 5 轮。

## 0. 数据与核对

- 清单 `inventory.csv`：123 个运行，其中 87 个走 GRSE 代码路径，36 个为 MASkills。
  - Qwen LoCoMo：multi-hop / temporal / single-hop × {GRSE, MASkills, G=4 independent, G=1, w/o structure}，各 3 次。
  - open-domain 单列：同样五种设置，各 3 次；配置是较短的 `locomo_cat3_structured_short`，于 11 月底另批运行。
  - Gemma LoCoMo：四个类别的 GRSE 与 MASkills，各 3 次。
  - 其他基准：HotpotQA（只有 GRSE）、MuSiQue、PhantomWiki，两个 actor。
  - 另列但不进入比较的运行：
    - w/o structure 被取代的 6 个旧运行（10-06/08 的 s43/s44）；
    - open-domain GRSE 的重跑 3 个（12-10，用户要求的重复，论文未用）。
- **w/o structure 原始运行已找到。** 它的运行名不带 `_structured` 后缀（旧方法名 "grpo"），完整副本在 003a `GRPOskill/experiments/grpo/runs/grpo_locomo_cat{1,2,4}[_s43|_s44]_*`，集群上只有不完整副本。open-domain 的 w/o structure 是集群上的 `grpo_rebuttal_cat3_short_wo_s4{2,3,4}`。
- **表格核对**（`anchor_check.csv`）：
  - 消融表 Qwen 四类 × 五种设置共 20 格，第 5 轮均值与论文全部一致（差 ≤0.05）。
  - 工作单的四个 multi-hop 锚点（第 1→5 轮）从原始题分独立重算，完全一致：GRSE 50.68→53.45，MASkills 51.58→46.70，independent 53.49→50.75，G=1 52.07→51.51。
- **评估口径**（`protocol` 列）：
  - LoCoMo：每轮测试与表格第 5 轮同协议，greedy（eval_temperature 0），题集固定。各方法共同题号覆盖率均为 1.0：multi-hop 156，temporal 179，open-domain 52，single-hop 453。
  - MuSiQue、HotpotQA：每轮“test”是训练中的 100 题评估，eval_temperature 未设（按采样），不是论文的 500 题 greedy 测试。只单列，不与论文数字混用。
  - PhantomWiki：运行内只保存第 0 轮和第 5 轮，所以没有曲线，只在清单中列出；论文用的是另做的 3 遍终点评估。
- **未找到的运行：** HotpotQA 的 MASkills 训练运行目录未定位，记为 NA。DAPO filter 不在工作单范围内，未纳入。
- **记录缺口：**
  - w/o structure 的 critic 不保存校验状态，也没有诊断字段，相关列为 N/A。
  - single-hop w/o s44 第 3 轮少 1 个 critic 文件（23/24）。
  - 所有运行都没有记录代码版本。
  - 温度 0 的 vLLM 也不完全确定：同一空库在 12 个 Qwen 运行中的第 0 轮分数，multi-hop 为 48.9–52.0，open-domain 为 36.9–42.8。这只作波动参照，不用于扣除噪声。
- **监督差异：** 主训练 LoCoMo 中，GRSE 代码路径的 critic 输入包含标注证据轮号（`critic.py` 的 task.evidence），MASkills 的 critic 不含。G=1、independent、w/o structure 走同一代码路径，应同样可见，但没有逐运行核实。A′ 清理输入的结果不能代替主训练对照。

## A. 演化曲线

文件：
- `curves_by_run.csv`：逐运行逐轮的 F1、正确率、拒答率、库大小、改动和接受的 agent 数。
- `run_summary.csv`：每个运行的 S0–S5、S5−S1、S5−S0、峰值−S5、首尾保留率和修复率、相邻轮改坏/改好数。
- 曲线图 `curves_lc_main3_{qwen,gemma}.png`、`curves_lc_open_domain_{qwen,gemma}.png`：灰线为单个运行，蓝线为均值。

**Qwen LoCoMo，3 次运行的均值。** S5−S1 后的括号是 3 次中为正的次数；保留和修复按第 1→5 轮计算，单位为 %。

| 任务 | GRSE | MASkills | G=4 indep | G=1 | w/o structure |
|---|---|---|---|---|---|
| multi-hop S5−S1 | +2.77 (3/3) | −4.88 (0/3) | −2.75 (0/3) | −0.56 (2/3) | +1.62 (2/3) |
| multi-hop 峰值−S5 | 0.49 | 5.58 | 2.75 | 2.12 | 1.90 |
| multi-hop 保留 / 修复 | 85.6 / 22.0 | 77.5 / 17.1 | 81.1 / 20.2 | 82.6 / 18.5 | 84.3 / 23.7 |
| temporal S5−S1 | +4.14 (3/3) | +1.36 (3/3) | +0.32 (2/3) | +1.60 (3/3) | +2.81 (3/3) |
| single-hop S5−S1 | −0.54 (2/3) | −1.37 (0/3) | −0.82 (1/3) | −0.22 (2/3) | +1.93 (3/3) |
| single-hop S5−S0 | −0.71 | NA | +1.08 | −0.05 | +5.43 |
| open-domain S5−S1（单列） | +0.62 (2/3) | +1.22 (2/3) | +1.05 (1/3) | −3.56 (0/3) | −0.06 (1/3) |

- **第 1 轮不是空库。** GRSE 的 multi-hop 和 temporal 在第 1 轮略低于第 0 轮（51.16→50.68，70.74→69.31），之后回升。S5−S0 为 +2.29 和 +2.71。
- MASkills 在 LoCoMo 上不评估第 0 轮，所以没有 S5−S0。
- **Gemma LoCoMo，GRSE 对 MASkills 的 S5−S1：**
  - multi-hop +3.90 (3/3) 对 +0.53 (1/3)
  - temporal +1.51 对 −0.66
  - single-hop +4.44 对 +0.86
  - open-domain +2.51 对 +2.44
- **MuSiQue（训练中 100 题评估，采样）的 S5−S1，GRSE 对 MASkills：** Qwen +3.39 对 +3.08，Gemma +3.86 对 +2.15。HotpotQA 的 GRSE 两个 actor 都接近平坦（+0.21、+0.77），基础分已在 80 左右。

**增益差区间**（`contrasts.csv`）：
- 做法：方法内对训练运行有放回重抽，各方法和起止轮共享同一批重抽题号，10,000 次，种子 20261224。LoCoMo 另按会话整体重抽，逐会话结果在 `contrasts_by_session.csv`；测试集只有 6 个会话（open-domain 5 个），这种重抽很粗。
- 95% 区间不含 0 的只有三项：
  - Qwen multi-hop GRSE − MASkills（S5−S1）：+7.6，区间 [2.2, 13.5]，按会话 [2.5, 12.8]；
  - Qwen multi-hop GRSE − independent：+5.5，区间 [0.1, 11.1]，按会话 [0.1, 9.3]；从第 0 轮起算为 +2.2，区间 [−2.7, 6.9]，含 0；
  - Qwen single-hop GRSE − w/o structure（S5−S0）：−6.1，区间 [−12.0, −0.8]，对 GRSE 不利。
- 其余比较（temporal、single-hop、open-domain、Gemma 全部、MuSiQue）的区间都含 0。

## B. 结构化失败分析

文件：
- `diagnosis_coverage.csv`：逐运行逐轮的覆盖情况。
- `failure_type_action.csv`：agent × 失败类型 × 动作，按有无满分参照、组内奖励是否全等、空库或已有技能分组，给出诊断条数和独立题数。
- `edit_linkage.csv`：按技能统计诊断数、聚合方向、实际候选差异和 gate。
- `edit_linkage_by_diagnosis.csv`：每条诊断的去向。
- `edit_operations_by_run.csv`：每个运行实际执行的操作数和聚合判定。
- `case_index.csv`：所有诊断的可追踪链路。
- `cases.md`：按固定规则选出的四个案例。

1. **覆盖与校验**（Qwen LoCoMo GRSE，60 个运行×轮次，1440 组）：
   - critic 输出 valid 1035、修复后可解析 342、partial 12、invalid 51，相对请求没有缺失。
   - 有诊断的组 1061，含 refine 或 induce 建议的组 1034，无诊断的组 328。
   - 有满分参照的组 482；组内奖励全等的组 606（多为全部失败）。
   - 1406 条诊断中，引用了成功对照的有 323 条。这些几乎全部出现在有满分参照的组里：这类组中 324 条诊断有 323 条引用成功对照，而没有满分参照的组没有一条引用。
   - “修复后可解析”只说明格式合法，不说明归因正确；本审计没有验证归因是否正确。
2. **失败类型与动作**（Qwen LoCoMo GRSE，1406 条）：
   - 按失败类型：skill_defect 473、skill_not_followed 394、missing_capability 353、answer_format 121、evidence_missing 28、handoff_error 19、tool_failure 10、uncertain 8。
   - 按 agent：agent_1（检索）652 条，agent_2（回答）753 条。
   - 按动作：refine 835、induce 512、none 59。
   - 工具失败或不确定的诊断中建议了非 none 动作的：所有基准、两个 actor 下都是 0 条。
   - 455 条诊断来自组内奖励全等的组，此时组内没有对比信息，诊断只能依据单次执行。
3. **从建议到执行**（瓶颈在这里）：
   - Qwen LoCoMo GRSE 的 835 条 refine 诊断中，目标技能在当轮候选里被改写的只有 94 条（11%），710 条未改（85%），31 条被删除。
   - 按技能聚合：聚合判定为 refine 的 132 个 skill×轮次中，只有 26 个被改写（20%）。
   - 原因在代码。refine 操作让优化模型输出基于锚点的编辑列表，锚点找不到或不唯一的编辑会被静默跳过（`maskills/core/optimizer.py::_apply_edits`）；没有生效时日志只记 `refine=0`。优化模型的原始输出未保存，所以无法区分是空编辑列表、解析失败还是锚点不匹配。
   - 结果是 LoCoMo 上实际执行的修改以 induce 为主：每个运行约 9 次新增，只有约 2–3 次改写。HotpotQA、MuSiQue、PhantomWiki 的改写成功率较高，每个运行约 8–9 次。
   - 这个操作是 MASkills 与 GRSE 共用的代码，因此是两者共同的限制，不是 GRSE 独有。
   - induce 诊断的同一 agent 在当轮几乎都新增了技能，但没有来源映射，只能说“同轮出现新增”。
   - none 不代表整库没有变化。整库是否被接受由 gate 决定，增益不能归给任何一条诊断。
4. **组件对照：**
   - **GRSE 对 G=4 independent：** 配置只差 `independent_rollouts`，critic 和结构化格式相同。independent 每次执行单独送 critic（每轮 96 个文件，每组 1 次执行），所以没有组内对比，引用成功对照的诊断按构造为 0。它的诊断量约为 GRSE 的 3.3 倍（4615 对 1406）。两者的失败类型分布相近：skill_defect 34% 对 37%，skill_not_followed 28% 对 27%，missing_capability 25% 对 22%。聚合方式都是按技能汇总全部诊断。
   - **GRSE 对 w/o structure：** w/o structure 没有诊断格式和校验，只有技能评分和残差。它实际执行的改写更多：multi-hop 每个运行 6.7 次、temporal 5.0、single-hop 4.7，GRSE 均为 2.3。逐轮日志齐全，所以这一对照有逐轮依据，不只是终点数字。
   - **G=1 对 MASkills：** 两者同时有训练解码和方法上的差异，不能用来估计结构组件的效应。
5. **案例**（`cases.md`，在 Qwen LoCoMo GRSE 表格运行的 1406 条诊断中按规则取第一个匹配）：
   - A 检索：9 个匹配；所选这例同时也是“验证分下降仍被接受”。
   - B 回答：3 个匹配。
   - C 合理不改：5 个匹配，组内奖励接近、类型为 uncertain、动作为 none。
   - D 误改：11 个匹配，验证分下降但仍在 δ=0.02 容差内被接受。
   - 每例都附组内奖励、引用步骤、诊断、聚合方向、技能差异和 gate。技能差异里还混有同轮其他诊断带来的编辑。训练题不在测试集中，所以不能追到测试结果。
6. **负结果：single-hop 去结构 64.7 对 GRSE 59.1**（`singlehop_*.csv`）：
   - w/o structure 的提升在第 1 轮就出现：S1 62.8，S5−S0 +5.4，3/3 为正。
   - 答案格式不能解释差距：未拒答答案的中位长度都是 3 个词；“含金标 token 但过长”的错答每个运行约 2 条，可以忽略。
   - 差距的来源：
     - 第 5 轮拒答：w/o structure 19.3，GRSE 37.3；GRSE 的拒答主要来自 grse/0 一次运行（53 条）；
     - 第 1→5 轮错改对：w/o structure 31.7，GRSE 17.3；
     - 实际改写次数：4.7 对 2.3。
   - 论文中“单跳增益主要来自反复改写答案格式规则”这句话：改写次数更多与之相符，但本审计没有给技能内容做类型标注，所以“答案格式规则”这一点没有核实；答案长度数据也不支持“格式”是主因。

## 三个问题的回答

**1. 哪些任务存在持续收益或后期退化？**
- **持续收益：** Qwen LoCoMo 的 multi-hop 和 temporal 上，GRSE 3/3 次运行 S5>S1，且峰值−S5 小于 0.5。Gemma LoCoMo 的 GRSE 四类 S5−S1 都为正（各 2/3 至 3/3）。
- **后期退化：** 最明显的是 Qwen multi-hop 的 MASkills（0/3，峰值−S5 为 5.6）和 independent（0/3），以及 open-domain 的 G=1（0/3）。
- **反例：**
  - single-hop 上 GRSE 没有收益（S5−S1 −0.54，S5−S0 −0.71），w/o structure 反而 3/3 为正；
  - open-domain 上各设置都接近零，区间很宽；
  - 第 0 轮同一空库就有约 3 F1（multi-hop）到 6 F1（open-domain）的波动。
- **不能推出：** 只有 multi-hop 的两项比较在题目+运行重抽下区间不含 0。每格只有 3 次运行、6 个会话，不能说 GRSE 在所有任务上都更稳定；曲线是事后探索，不能用来选 checkpoint。

**2. 结构化分析如何影响编辑建议、在哪些条件下受限？**
- **影响：**
  - 诊断覆盖率高，只有 3.5% 无效；
  - 工具失败和不确定的诊断都没有建议修改；
  - 有满分参照时几乎都会引用成功对照（323/324）；
  - agent 和失败类型分布能区分检索问题和回答问题。
- **限制：**
  - 42% 的组内奖励全等，没有组内对比；
  - 没有满分参照时，诊断从不引用成功对照；
  - 最大的瓶颈在执行：refine 建议只有约 11% 真正改写了目标技能，LoCoMo 上的修改主要靠新增技能；
  - 整库 gate 使单条诊断的作用无法识别。
- **反例：** w/o structure 没有诊断格式，实际改写反而更多，single-hop 终点也更高。
- **不能推出：** 不能说诊断格式提高了编辑质量；也不能把整库增益归给某条诊断或某种失败类型。

**3. 组比较与结构化分析各有什么同预算证据？**
- **组比较：**
  - GRSE 对 G=4 independent 是同预算对比，每题 4 次执行，配置只差 independent_rollouts。multi-hop 的 S5−S1 差 +5.5，区间 [0.1, 11.1]，含义是 independent 后期下滑而 GRSE 上升。
  - 但从第 0 轮起算，差值为 +2.2，区间含 0；temporal 为 +3.8，区间含 0；single-hop 和 open-domain 接近零。
- **结构化分析：** GRSE 对 w/o structure 同为 G=4，预算相同。
  - multi-hop、temporal 的 S5−S1 差分别为 +1.1、+1.3，区间均含 0；
  - single-hop 上 S5−S0 为 −6.1，区间不含 0，对 GRSE 不利；
  - open-domain 接近零。
- **反例与限制：**
  - G=1 对 MASkills 混有训练解码差异，不用于估计结构的效应；
  - critic 可见证据轮号是 GRSE 代码路径的共同监督差异，影响 GRSE 对 MASkills 的比较，不影响 GRSE 内部的消融比较。
- **不能推出：** 结构化分析带来终点增益的证据不足；组比较的证据也只集中在 multi-hop 的轨迹形状上。

## 写作分支判断（供本地端参考）

- 趋势在不同任务和 actor 之间并不一致。较稳的发现只在 multi-hop 上（Qwen 的轨迹差异，Gemma 的方向一致），适合写成条件性发现。
- 结构化分析的价值更适合写成机制和可审计性（覆盖率、约束得到遵守、引用对照），不宜写成终点增益。
- 应保留 single-hop 去结构更好这一负结果，以及 refine 执行率低这一共同限制。
- 未继续扩实验，也没有申请 GPU。

## 复现

`code/`：
- `ed_build_runlists.py` 生成 `runs_003a.tsv` 和 `runs_rohpc.tsv`。
- `ed_extract.py`、`ed_answers.py`：只读抽取（003a 的 md5 与本地一致）。
- `ed_analyze.py`：清单、曲线、比较、覆盖、类型、链路和图。
- `ed_cases.py`、`ed_singlehop.py`、`ed_ops.py`。

运行方式与原始日志打包位置见下文“日志归档”。

## 日志归档（集群）

`/rodata/mi2c/banerjeei/m350052/grse_analysis_logs_evolution_dynamics_20261224/`
- 003a / 共享存储上的 78 个运行目录，每个一个 tar.gz，各附 md5。
- 集群上原有的 45 个运行没有复制，`MANIFEST.csv` 记录了它们的原路径。
- 逐运行抽取 JSON、脚本和 README 也在其中。该目录不进 git。
