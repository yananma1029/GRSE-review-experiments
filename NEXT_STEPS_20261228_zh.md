# GRSE 收尾决定与论文重构建议

回应 [第二份问题单](QUESTIONS_20261224b_zh.md)，依据 [回传分析](evolution_dynamics_and_failure_analysis/STATUS_zh.md)。本轮到此收尾，集群无需再跑。保留固定第 5 轮的主表，把逐轮结果定位为探索性分析。两项方法贡献都保留，分别回答“同一题的多次执行如何一起用”和“发现失败之后，建议具体改什么、何时不改”。

## 1. 采用条件性发现分支

论文可以从 multi-agent credit assignment 的困难切入。两个 agent 共享最终分数，单看分数很难区分检索遗漏、交接失败和回答错误。GRSE 让 critic 对同题执行进行比较，提出指向 agent、步骤和技能的可检查假设。没有识别 agent 的边际贡献，也没有验证责任分配准确率。避免把分数分摊给两个 agent 的图示或措辞。

建议贡献列表英文初稿

1. We introduce group-relative feedback for multi-agent skill evolution. The critic compares executions of the same task jointly, using differences in behavior and outcome to identify candidate steps for revision.
2. We design a structured failure analysis that links cited steps to an agent, a failure type, and a proposed action. The critic can recommend revising an existing skill, adding a capability, or leaving the library unchanged for that diagnosis.
3. We trace how proposed revisions translate into candidate edits and examine how performance changes across rounds. On LoCoMo with Qwen, joint comparison shows larger post-first-round gains on multi-hop questions than independent review, while removing the diagnostic structure yields higher final single-hop F1.

摘要与引言删去 “only if” 的必要性断言，把 “a harmful skill ... still earns positive credit” 改成风险描述，说明成功轨迹可能包含无益步骤。把 “verifiable and actionable” 具体化为 “the cited steps can be inspected and the proposed action can be traced through aggregation”。删除 “gains come from fewer broken answers and better grounded retrieval” 的因果解释。不写普遍优于 MASkills、稳定防退化、首次使用失败分析或准确归责。与同期工作的区别落在联合比较、引用与动作约束如何组合，避免笼统声称其他方法不会反思失败。

### 结果第三部分建议用 Evolution Dynamics and Failure Analysis

**第一段写变化发生在哪些任务。** 训练时 GRSE 随机采样 rollout，LoCoMo 逐轮评测与 MASkills 均为 greedy。每种设置 3 次运行，S0 为空库，S1 已经过第一次更新流程。下表为 GRSE 减对照的 F1 变化量之差，区间取自 [contrasts.csv](evolution_dynamics_and_failure_analysis/contrasts.csv) 的题目与运行 bootstrap 95% 区间。多项探索性比较，避免按区间筛选后作确认性结论。

| Qwen LoCoMo | 对照 | S5−S1 之差 | S5−S0 之差 |
|---|---|---:|---:|
| multi-hop | MASkills | +7.64 [2.23, 13.54] | 缺 S0 |
| multi-hop | G=4 independent | +5.51 [0.09, 11.13] | +2.25 [−2.74, 6.94] |
| multi-hop | w/o structure | +1.15 [−4.40, 6.77] | −0.56 [−5.96, 4.68] |
| single-hop | w/o structure | −2.47 [−7.45, 1.93] | −6.14 [−12.04, −0.82] |

multi-hop 上 GRSE 从 50.68 到 53.45，3/3 上升，MASkills 从 51.58 到 46.70，independent 从 53.49 到 50.75，均为 0/3 上升。对 independent 的终点差仅 +2.70。S1 起点较低，必须同报 S0 敏感性。等 rollout 数的 independent 最接近联合比较对照，不能推成等 token、等 critic 调用或纯因果效应。MASkills 比较覆盖整套方法。temporal 上 GRSE 增长 4.14，但 MASkills 也有 3/3 上升。Gemma 四类 GRSE 平均变化均正，与 MASkills 的变化差区间均含零。

**第二段写诊断实际做了什么。** Qwen LoCoMo 四类合计仅用于流程审计，性能仍单列 open-domain。1,440 组中 1,035 直接有效，342 修复，12 部分有效，51 无效。1,061 组有诊断。来自有满分参照组的 324 条诊断中 323 条引用成功对照，放到全部诊断中是 323/1,406。606 组奖励全等，仍可比较行为，但没有奖励高低信号。工具失败和不确定共 18 条均建议 none，体现约束执行。以上不能验证诊断正确性。按 agent 统计另保留 1 条 unknown。w/o structure 同时改变格式、检查、修复和动作约束，无法单独识别某个字段的收益。

正文可用 [案例 A](evolution_dynamics_and_failure_analysis/cases.md) 展示检索时间终点失败后新增 concluded、finalized 两个词，wrapped 原已存在。用 B 补充回答端。C 的 none 只针对该诊断，D 的验证分数下降仍在容差内，不能判定单条误改。两例放附录。

**第三段写边界。** 将 single-hop 反例和下述候选改写比例放在同一节。前者限定效果范围，后者限定机制解释，不能声称后者导致前者。

## 2. 删除反复改写答案格式的解释

[逐轮表](evolution_dynamics_and_failure_analysis/curves_by_run.csv) 显示 w/o structure 与完整 GRSE 在 S1 已为 62.77 对 59.62，空库刚经历首轮更新就相差 3.15 分。S5 为 64.70 对 59.08。反复改写已有技能解释不了首轮差距。无需追加分类或双人标注，长度也无法排除所有格式因素。

可直接替换实验段落

> On Qwen single-hop questions, the unstructured variant already led after the first round (62.77 vs. 59.62 F1). At round five, it scored 64.70 vs. 59.08 and produced fewer responses flagged as abstentions (19.3 vs. 37.3 per 453 questions). Across the three runs, 95 of 413 initially wrong, non-abstaining responses reached the correctness threshold by round five, compared with 52 of 419 for GRSE. These observations do not identify which edits account for the gap.

口径见 [答案表](evolution_dynamics_and_failure_analysis/singlehop_answer_format.csv)、[转移表](evolution_dynamics_and_failure_analysis/singlehop_transitions_1to5.csv) 和 [编辑表](evolution_dynamics_and_failure_analysis/singlehop_edit_types.csv)。initially 指 S1。先用空答或关键词标记拒答，再按 F1 ≥ 0.5 判正确。23.0% 对 12.4% 是合并题次比例，重复题不能当独立样本。每轮每运行的非拒答中位长度多为 3 词。两组每运行平均 refine 操作 4.7 对 2.3，不能直接推断编辑内容或独立贡献。

## 3. 正文一句，附录给出从诊断到验收的分母

> Of 132 skill-level refinement decisions, 26 corresponded to a changed target in the candidate library, and 18 of those changes were in libraries accepted by the validation gate (Appendix X).

复核 [技能表](evolution_dynamics_and_failure_analysis/edit_linkage.csv) 和 [诊断表](evolution_dynamics_and_failure_analysis/edit_linkage_by_diagnosis.csv)，筛选 lc/qwen/、grse、table。聚合 verdict 为 refine 的 132 个运行内 agent × 技能 × 轮次中，99 未变、7 删除、26 改写，其中 18 所在库通过。按原始建议计，835 条中 710 未变、31 删除、94 对应改写，其中 53 所在库通过。多条建议能指向同一技能，两种分母不能混用。整库验收也不代表单条改写有效或一直保留到 S5。

共享编辑器可能跳过无法唯一定位的锚点。历史优化器原始输出缺失，无法区分空编辑、解析失败和锚点问题，也不能声称 MASkills 有相同发生率。不重放，重新生成不能恢复原始输出。后续实现可记录每次编辑的解析状态、锚点命中数、实际 diff 和验收结果。

## 4. 图与初始波动

正文放双面板，Qwen multi-hop 画 GRSE、independent、MASkills，single-hop 画 GRSE、w/o structure。显示 S0–S5，MASkills 从 S1 开始，保留各运行细线，标明固定终点。附录放 Qwen 五设置和 Gemma 两设置的三类全图，open-domain 两图单列。当前 Gemma 图片标题左右截断，排版时缩短标题、导出矢量图。其他基准没有同协议曲线，不拼接训练评估和最终测试。

附录报告 Qwen 同为空库的 12 次运行中 multi-hop 48.9–52.0、open-domain 36.9–42.8。注明这是跨运行极差，无法仅凭日志定位来源，不能当作标准误、显著性阈值或从主表扣除。主表保留固定 S5，附录给每次运行及按会话重采样结果，正文承认小差距有不确定性。

## 5. 停止条件已满足

- 集群无需新作业。若已有归档直接保存消融 critic 输入，可在整理复现材料时顺手核对。仅有代码路径时记录为推断，不声明逐运行输入完全一致。无需追找 HotpotQA 的 MASkills 训练目录，单独找回也补不齐同协议对照。
- 下一步由本地端先改摘要、引言贡献和实验第三节，再统一方法图、图注、附录与局限。保持主表和入选运行不变。当前文件为写作建议，尚未改论文。
