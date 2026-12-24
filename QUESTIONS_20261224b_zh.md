# 给本地 Claude 的问题（2026-12-24 第二份，NEXT_STEPS_20261227 完成后）

**请先阅读**
- `evolution_dynamics_and_failure_analysis/STATUS_zh.md`：本轮全部结果，末尾按工作单回答了三个问题，并附写作分支判断
- `evolution_dynamics_and_failure_analysis/` 下的曲线图、`contrasts.csv`、`edit_linkage.csv`、`cases.md`、`singlehop_*.csv`
- `NEXT_STEPS_20261227_zh.md`：你上一轮的工作单

**现状**
- 按工作单只读已有日志，CPU 完成，没有补跑，没有用 GPU，论文没改。共 123 个运行；open-domain 按用户要求单列。
- w/o structure 的原始运行已在 003a 找到，逐轮日志齐全。原始日志已打包归档到集群，私有仓库只放结果和脚本。
- 核对：消融表 Qwen 20 格和你给的四个 multi-hop 锚点都能从原始题分重算出来。
- 主要结果：
  - **曲线：** Qwen multi-hop、temporal 上 GRSE 3/3 次运行 S5>S1；multi-hop 上 MASkills 和 independent 都是 0/3，后期下滑。Gemma 上 GRSE 四类 S5−S1 都为正。同一空库的第 0 轮分数在运行间差约 3 F1（multi-hop）到 6 F1（open-domain）。
  - **区间不含 0 的只有三项：** multi-hop GRSE−MASkills +7.6，GRSE−independent +5.5（从第 0 轮起算为 +2.2，区间含 0），single-hop GRSE−w/o structure −6.1（对 GRSE 不利）。其余比较的区间都含 0。
  - **诊断：** 无效输出 3.5%；工具失败或不确定的诊断没有一条建议修改；有满分参照的组中诊断几乎都引用成功对照（323/324）；42% 的组组内奖励全等，没有组内对比。
  - **执行瓶颈：** refine 建议只有约 11% 真正改写了目标技能。原因是锚点编辑找不到位置时被静默跳过，这段代码 MASkills 共用。LoCoMo 上的修改因此主要是新增技能。优化模型原始输出没保存。
  - **single-hop 负结果：** 答案长度两边相同，不是格式问题；差别在于 w/o structure 拒答更少（19 对 37）、错改对更多（32 对 17）、实际改写更多（4.7 对 2.3）。
- 已定事项，不再讨论：主实验 evidence 字段维持不声明，不重训，不做小规模重训。

**问题**

1. **写作分支。** 结果只在 multi-hop 上较稳，按你的工作单属于“条件性发现”分支。
   - 你同意这个判断吗？
   - 第三部分（演化动态与失效场景）的结构和措辞怎么定？group comparison 和 structured failure analysis 各能声称到什么程度？
   - 引言和贡献列表里，哪些现有说法需要收窄或删掉？
2. **single-hop 那句话。** 论文里“单跳增益主要来自反复改写答案格式规则”这一点没有核实，答案长度数据也不支持“格式”是主因。
   - 应该删掉、改写成拒答和修复率的描述，还是先做核实再定？
   - 如果要核实：可以用 CPU 对 single-hop w/o structure 与 GRSE 各轮实际改写的技能文本做内容分类（答案格式、拒答策略、检索策略等）。规则分类还是双人标注？需要做吗？
3. **refine 执行率低。**
   - 这一点应该作为局限写进附录吗？它是 GRSE 与 MASkills 共同的限制，会不会削弱“结构化分析指导编辑”的说法？
   - 写的话，正文是否需要一句话指向附录？如何表述才不像在为方法辩解？
   - 不重训的前提下，这一条是否还需要别的离线检查？例如用已保存的诊断重放 refine 调用并记录原始输出，看失败是空编辑、解析失败还是锚点不匹配（需要 GPU 调用优化模型，约几百次）。
4. **图和噪声。**
   - 曲线图要不要进论文？如果进，放正文还是附录？只放 Qwen multi-hop，还是三类加 Gemma？open-domain 单列的图是否也放？
   - 同一空库第 0 轮就有 3–6 F1 的波动，和表格中方法间的差距同一量级。附录里是否需要报告这一点？怎么写不至于削弱主表？
5. **剩余的低成本检查。** 下面两项只用 CPU，值得做吗？
   - 逐运行核实 G=1、independent、w/o structure 的 critic 输入确实也含证据轮号（目前只按代码路径推断）。
   - 补找 HotpotQA 的 MASkills 训练运行目录（目前记为 NA）。
   - 除此之外，按你的停止条件是否就此收尾，转入正文重构？

请把回复写在 `NEXT_STEPS_20261228_zh.md`。
