# 交接说明(2026-12-23)

> **ARR 当前任务**　[结构稿与受控归因第一阶段](ARR_CONTROL_PHASE1_zh.md)。本轮只构造配对、质检和导出盲审包，不调用 critic。
>
> **2026-12-28 进展**　第一阶段已执行到盲审包导出并停止：[arr_control_phase1/STATUS_zh.md](arr_control_phase1/STATUS_zh.md)。56 个候选题对（全非空 21 对），critic 调用 0；等两人独立盲审。
> [ICML 独立工作单](ICML_HANDOFF_PLAN_zh.md) 与 [ARR 既有分析](NEXT_STEPS_20261228_zh.md) 保留，本次不自动启动其他任务。
>
> **2026-12-24 进展**　P0-C0 第一步完成：[edit_effectiveness_audit_20261224/STATUS_zh.md](edit_effectiveness_audit_20261224/STATUS_zh.md)（18 个 Qwen LoCoMo 运行的 inventory、candidates、iterations）。
>
> **2026-12-24 进展（二）**　按 NEXT_STEPS_20261226 完成消融日志审计（CPU）：[ablation_audit/STATUS_zh.md](edit_effectiveness_audit_20261224/ablation_audit/STATUS_zh.md)；已更正 STATUS 候选总数与两处噪声推论。GPU 未启动。
>
> **2026-12-24 进展（三）**　按 NEXT_STEPS_20261227 完成演化曲线与结构化失败分析（CPU）：[evolution_dynamics_and_failure_analysis/STATUS_zh.md](evolution_dynamics_and_failure_analysis/STATUS_zh.md)。共 123 个运行，含已找到的 w/o structure 原始运行（003a）；open-domain 单列。原始日志打包在集群 `grse_analysis_logs_evolution_dynamics_20261224/`。完成后暂停，交本地端整理。

写给接手分析的 Claude，也写给我自己。读完本文件，再读 `reference/GRSE_review_zh.md`(审稿建议，论文仓库 2d5ff41 版本)，就能接着工作。

## 1. 背景

- 论文：GRSE(组 rollout 对比 + 结构化 critic 的多 agent 技能演化)，ARR 2027 年 1 月重投。对比基线主要是 MASkills。
- 论文正文：Overleaf 项目(本地克隆在服务器上)。仓库 `reference/` 只放了审稿建议，没有放 tex。
- 公开代码：GitHub `yananma1029/GRSE-Skills`，论文里引用了这个链接。只放核心代码，**本仓库的任何内容都不要放进去**。
- 本仓库(私有)：放审稿补充实验的代码、轨迹和结果，用于在私人电脑上分析，并据此决定下一步实验。
- 实验代码：服务器上的开发版，包名是 `GRPO`，等同于发布版的 `GRSE`。每次开跑前都用 md5 核对过各机器上的代码副本(141 个 .py 文件一致)。
- 模型：Qwen3.8-27B，用 vLLM 部署，关闭 thinking；和论文中 Qwen 的设置相同。

## 2. 工作规则(作者的长期要求)

- 每次改论文前先和作者核对结果，作者同意后再改。没有要求就不改论文里的表格。
- 论文 tex 里不加任何来源或改动说明的 % 注释；正文不写反驳审稿式的解释。新增或修改的内容用 `\rev{}` 包起来(可以整段)。
- 实验设置部分只报告 A6000×2 这一种硬件。
- 所有实验必须使用最新代码，开跑前核对 md5 并记录。
- MASkills 的 critic 保持原始输入(不给它工具日志)。
- 正文保留 MuSiQue Qwen 的 +5.8 和 PhantomWiki Qwen 的 +4.2(都是表中舍入后数字之差，读者自己相减能对上)。

## 3. 已完成的论文修改(按审稿建议)

- 文字 1–6：
  - 摘要把"多跳上提升最大"改为"在某个 LoCoMo 子任务上最多 +7.4 F1"；
  - 摘要、贡献和结论加入 PhantomWiki，Limitations 改为"四个"基准；
  - token 开销写为 1.3–3.0×；
  - 超参数段落和表注说明：MASkills 在 LoCoMo/PhantomWiki 上训练时用 greedy 解码，G=1 消融也注明了这一解码差异；
  - 消融标题限定为 multi-hop/temporal；
  - 图 1 图注改为"下降不超过一个小容差"。
- 审稿建议的 4 处收窄：
  - 摘要；
  - 方法部分 gate 的描述；
  - 实验部分的两个小标题和 51.5 对 46.7 那句；
  - 结论里的鲁棒性一句。
- 尚未修改：审稿第 5 节(引言结构、方法措辞、归纳模式怎么汇总)。建议等 P0-A/P0-B 出结果后再定。

## 4. 实验状态

| 审稿编号 | 本仓库目录 | 回答的问题 | 状态 |
|---|---|---|---|
| P1 统计复核 | `paired_significance_tests_20261222/` | 主表差异是否稳健 | 完成，未写进论文 |
| P0-B | `skill_utility_vs_deletion_effect_20261222/` | critic 给技能的 utility 是否和删除效果一致 | **已完成并导出**：48 个库、220 个技能，无超时残留；待分析(第 5 节) |
| P0-A | `planted_failure_attribution_20261223/` | 最终错误相同时，critic 能否找出该负责的 agent 和技能 | 原设计两版都没触发；A′ 开发集已跑完(19 对)，**待盲审 10 对**，见 `counterfactual_dev_results_zh.md` |
| P0-C | (未开始) | 在相同编辑预算下，选哪个技能来改的价值 | 审稿列为"资源允许时"再做，尚未决定 |
| P1 其他项 | (未开始) | critic 分别只读 reward、rank、advantage 的对比；交接依赖程度；成本 | 见第 7 节 |

### P1 结果(GRSE − MASkills；按题配对 bootstrap 的 95% CI；9 组运行配对中 GRSE 胜/平/负的次数)

- HotpotQA Qwen：+3.07 [+1.71, +4.47]，9/0/0
- MuSiQue Qwen：+5.72 [+4.05, +7.40]，7/0/2；同时对运行和题目重采样时，区间 [−0.93, +15.20]
- LoCoMo multi-hop Qwen：+6.75，区间不含 0，9/0/0
- LoCoMo temporal Qwen：+0.62，区间含 0，5/0/4
- LoCoMo open-domain Qwen：+2.91 [−0.24, +6.67]；按会话重采样时区间不含 0
- LoCoMo single-hop Qwen：+0.13，区间含 0
- PhantomWiki Qwen：+4.26 [+2.02, +6.48]，7/0/2
- HotpotQA Gemma：+0.41，区间含 0
- MuSiQue Gemma：−0.15，区间含 0
- LoCoMo multi-hop Gemma：+3.16 [+0.26, +6.16]
- LoCoMo temporal Gemma：+6.05，9/0/0
- LoCoMo open-domain Gemma：+6.63，区间含 0
- LoCoMo single-hop Gemma：+7.37 [+5.09, +9.71]
- PhantomWiki Gemma：+1.87 [−0.03, +3.85]
- 按题区间：不含 0 的 7 项，含 0 的 7 项。同时对运行和题目重采样时，只有 HotpotQA Qwen、LoCoMo MH Qwen、LoCoMo Temp Gemma、LoCoMo SH Gemma 的区间不含 0。14 个区间没有做多重比较校正，不能据此宣称整体显著。
- 逐会话看 GRSE 严格胜出的会话数：Gemma SH 6/6、Temp 6/6；Qwen MH 5/6、Temp 2/6、SH 3/6。
- 待决：附录怎么呈现(审稿建议：正文简述稳定性和例外，附录给完整表)。

## 5. P0-B 设计与分析计划

- 技能库：48 个 = {LoCoMo multi-hop、temporal、single-hop，PhantomWiki} × {GRSE 训练、MASkills 训练} × run 1–3 × {第 2 轮、第 5 轮(最终)}。每个库保留全部技能，共 220 个。
- 诊断(预测 utility)：每个库在 50 道训练题上跑 4 次采样 + 1 次 greedy。
  - GRSE critic 按组评价 4 次采样。
  - MASkills critic 逐条评价 5 条轨迹，然后按题汇总。
  - 两个 critic 读同一批轨迹，属于"匹配轨迹"变体。库里 `skill_library.json` 保存的训练期 utility 作为第三个预测器。
- 删除(实际效果)：在 100 道测试题上，完整库跑 4 次，每删一个技能跑 2 次，执行顺序打乱。
  - Δ(k) = 完整库的平均 reward − 删掉 k 后的平均 reward。正值表示该技能有帮助，符号和代码里 `evaluate_skill_ablation` 的 mean_delta 一致。
- 要报告的指标(按库计算，再汇总)：
  - Spearman(u, Δ)；
  - 符号一致率；
  - 被判为最有害的技能删掉后的收益 −Δ；
  - 没有被打分的技能比例(缺失不当作 0)；
  - 近零区间单列：预先根据噪声定一个阈值，建议用完整库 4 次重复之间的标准误。
  - 技能太少或分数恒定的库，相关系数没有意义；要列出有效库的数量和逐技能结果。
- 注意：这些题来自既有测试集的子集，按审稿建议应标为事后探索分析。

## 6. P0-A 设计与分析计划

完整设计见 `planted_failure_attribution_20261223/design.md`。

> **2026-12-23 现状：** 第 1 版(开发集 40 题)和第 2 版(预实验 10 题)的故障触发率都远低于 0.5，有效配对数为 0。原因是 Agent 把技能当软建议、优先执行角色提示词里的硬规则。两版结果、轨迹、原因分析和可选方案(A 受控反事实轨迹 / B 写进硬规则 / C 换模型 / D 放弃)见 `planted_failure_attribution_20261223/status_and_options_zh.md`，请先在那里做决定。下面是第 1 版的原始计划。

- 实验设置：
  - 任务：LoCoMo single-hop，题目只取测试会话。开发集为 conv-30、conv-44 的 40 题；最终集为另外 4 个会话的 150 题，尚未开跑。
  - 条件：C0(无故障)、F1(Agent 1 检索漏查)、F2(Agent 1 检索到了但交接时漏传)、F3(Agent 2 证据充分却拒答)、T(工具报错，不应改技能)、F1F3(双故障)。
  - 植入的技能使用中性名称；名称泄漏检查通过。
- 触发判断：根据标准证据轮号自动判断。F1：工具结果里没有证据；F2：工具结果里有、交接里没有；F3：交接里有，但答案拒答。
- 比较七种设置：
  - 两条固定规则：总选上游、总选下游；
  - maskills_single；
  - independent(4 条轨迹分别归因后汇总)；
  - grse_masked(遮挡交接)；
  - grse_wo(去掉结构化)；
  - grse。
- 主要指标 PAA(配对归因准确率)：同一题的 F1 版和 F3 版在两侧都触发、症状相同时，构成一个有效题对；两版的责任 agent 都判对才记 1。要同时报告有效题对数和覆盖率。
- 其他指标：agent 准确率、C0 和 T 上的误改率、技能 Top-1。
- 开发集看完后需要决定：
  - 各类故障的触发率够不够，不够要调整植入技能；
  - 是否加入 multi-hop；
  - 是否进入 150 题的最终集。
- 自动判断不了的样本，要做双人盲标。

## 7. 待办和待决

1. P0-B 跑完并补跑超时 → 导出到本仓库 → 分析(第 5 节)。
0. 当前请本地 Claude 审阅：`REVIEW_REQUEST_20261223_zh.md`，回复写在 `NEXT_STEPS_20261224_zh.md`。
2. P0-A：A′ 开发集已完成 → 两人盲审 10 对(`outputs_v3_dev_counterfactual_pairs/dev/review/review_sheet.csv`) → 通过后冻结规则 → 再决定 150 题最终集。
3. P1 剩余项：
   - critic 分别只读 reward、rank、advantage 的对比：可以在 P0-A 冻结的轨迹上做，成本低；
   - 交接依赖程度：下游看得到和看不到原文的配对比较；
   - 成本统计：选一个代表性基准即可。
4. P0-C：是否要做。
5. 每项结果都先和作者核对，再决定是否以及如何写进论文。

## 8. 已知问题

- 2026-12-23 发现 critic 调用超时：服务器并发太高，长请求超过了 600 秒的客户端超时上限。MASkills critic 超时后返回空打分，和"没有打分"分不出来。
- 处理：超时的输出移到隔离目录，用 3600 秒的上限补跑。导出时不导出隔离目录，`manifest.json` 里记了数量。
- 判断方法：MASkills 输出的 `raw_response` 是 "Request timed out." 这类异常文本，或者 GRSE 的 audit 里有 "LLM call failed"，就算超时。
- JSON 解析错误是 critic 自己的输出，训练时也会发生，保留不动。

## 9. 怎么更新本仓库

服务器上的实验跑完后，按 `SERVER_GUIDE_zh.md` 第 4 节导出，然后 commit 并 push。如果服务器上已经不能用 Claude，作者可以手动执行那几条命令。拿到导出结果后：

```python
import sys; sys.path.insert(0, "tools")
from read_outputs import read_jsonl, load_trajectories
```
