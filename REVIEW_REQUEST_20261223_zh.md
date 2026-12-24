# 审阅请求：P0-A A′ 开发集结果与 P0-B 导出（2026-12-23）

写给作者本地电脑上的 Claude。上次你在 `NEXT_STEPS_zh.md`（基于 6cc4212）给了建议。rohpc 上的 Claude 已按建议完成 A′ 开发集和盲审，并导出了 P0-B 全部数据。这次想请你判断能否进入最终集，以及 P0-B 怎么分析。

## 1. 先读这些（按顺序）

1. `planted_failure_attribution_20261223/counterfactual_dev_results_zh.md`：A′ 的做法、19 对的结果、两人盲审、发现的构造问题。
2. `planted_failure_attribution_20261223/code/p0a_cf.py`：A′ 的构造和统计代码；`code/p0a.py` 里的 `mask_handoff`（已修）、`skill_only_call`。
3. `planted_failure_attribution_20261223/outputs_v3_dev_counterfactual_pairs/dev/`：
   - `pairs.json`：每对的标签和构造记录；
   - `groups/U.jsonl.gz`、`groups/D.jsonl.gz`：critic 实际读到的轨迹；
   - `critics/*.jsonl.gz`：各 critic 的输出；
   - `review/review_sheet.csv`（评审人 1）、`review/review_sheet_1.csv`（评审人 2）、`review/review_key_DO_NOT_SHOW_REVIEWERS.json`。
4. `skill_utility_vs_deletion_effect_20261222/manifest.json` 与 `libraries/`：P0-B 全部 48 个库。
5. 读取方法见 `tools/read_outputs.py`；在仓库根目录执行 `sys.path.insert(0, "tools")` 后，用 `load_trajectories` 或 `read_jsonl`。

## 2. 你上次的建议，执行情况

**已按建议做的**
- 第 2 节第 1 条：`mask_handoff` 改为按消息边界遮挡。四种边界情况的回归测试通过，第 1 版 1200 条轨迹全部能正确遮挡。
- 第 2 节第 2 条：A′ 的报告把 critic 输出分为缺失 / 程序错误 / 模型输出无效 / 有效但没建议 / 并列 / 明确选择六类。
- 第 3 节第 1–2 条：复用第 1 版 C0 的 40 题和同一个库。U 侧删证据后由原回答 Agent 真实重答；D 侧用同样的错误答案做受控替换。两侧重新评分，去掉了 token 计数，标签与 critic 输入分开，没有伪造技能调用。
- 第 3 节第 4 条：G=4 为 2 条相同参照 + 2 条来自不同源轨迹的故障；不足时退到 G=2，没有复制轨迹凑数。两侧顺序和得分向量相同。加了 skill_only 泄漏检查。
- 第 3 节第 5 条：按技能负分得到的 agent PAA 与结构化诊断的 agent 定位分开报告，没有字段的方法不补造。
- 第 3 节第 6 条：两人独立盲审 10 对。责任方一致率 95%，两人都认可的配对 8/10。

**没做或做法不同的（请判断是否需要补）**
- 第 2 节第 3 条（逐条联合判断触发与拒答、配对 ID、Top-1 比较 (agent, skill_id)）：只针对已暂停的第 1、2 版报告代码，没有改。A′ 是按构造配对，不依赖触发判断。
- 第 2 节第 4 条（另加"同一 GRSE critic 对每条单独评分再汇总"的对照）：没有做。independent 仍是 MASkills 逐条 critic。
- 第 3 节第 3 条（拒答与角色冲突时改用错误实体答案）：没有尝试。U 侧 79% 是拒答，其余是回答 Agent 自己编的错误答案。
- U 侧重答使用与源轨迹相同的采样温度，只调用一次，没有固定随机种子。
- 只有 G=4 和 G=2 两种组；19 对中 5 对是 G=2。

## 3. 想请你回答的问题

**P0-A**
1. 结果显示：按技能负分的 agent PAA 所有方法都在 0.00–0.16，GRSE 结构化诊断定位 17/19，遮挡交接后 0/19。主要原因是库里没有与拒答相关的下游技能，D 侧 critic 大多"不建议修改"。
   - 这种情况下，论文和回复审稿时应以哪个指标为主？诊断定位是 GRSE 独有的字段，怎样表述才公平？
   - 是否需要另做一版：两侧库中都有与故障相关的候选技能（例如上游放一个检索技能、下游放一个作答规则技能，且两侧完全相同），这样技能级指标才有意义？如果需要，源轨迹必须用这个库重新生成。
2. 冻结规则前，是否加入"U 侧只保留拒答样本"？评审人对第 15 条（交接残留相关内容，回答 Agent 硬凑答案）意见不一。还是保留这类样本，单独报告？
3. 第 19 条：交接只剩一个提问句，回答 Agent 拒答。评审人 1 判 agent_1，评审人 2 判 unclear。最终统计时这一对怎么处理？
4. 最终集（其余 4 个会话的 150 题）：
   - 规则冻结后直接跑，还是先补上第 2 节里没做的某几项？
   - 最终集需要人工审多少对（全部，还是抽样）？
   - 需要报告的统计量和置信区间怎么定（按题 bootstrap？）。
5. 第 2 节"没做或做法不同"的各项里，哪些必须在最终集之前补？

**P0-B**
6. 数据已全部导出：48 个库、220 个技能；每个库 250 条诊断 rollout、50 份 GRSE 打分、250 份 MASkills 打分；删除评测 full ×4、每个技能 ×2。按你在 `NEXT_STEPS_zh.md` 第 4 节写的分析方法，你是直接在本地用仓库数据做分析，还是要 rohpc 上的 Claude 来做？
   - 如果你来做，请把分析代码和结果放进 `skill_utility_vs_deletion_effect_20261222/analysis/`。
   - 如果 rohpc 来做，请写明要输出哪些表。

## 4. 回复方式

请把意见写成新文件 `NEXT_STEPS_20261224_zh.md` 放在仓库根目录，作者 push 后 rohpc 上的 Claude 会照着执行。需要服务器资源的步骤请写明；不需要 GPU 的分析可以直接在本地做。
