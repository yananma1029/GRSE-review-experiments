 # GRSE 审稿意见与实验计划

评阅对象为本地 6acd4a2cb7eb0c1a907d45f0 的 LaTeX 主稿、附录、表格与提示词。以下数值来自稿件，未复跑训练。公开的[同名 GRSE 稿件](https://arxiv.org/abs/2610.27227)不作为独立证据。

## 修订进度（2026-12-22，正文版本 c5eb656）

已核对本轮正文修改。四个基准、最大增益 +7.4 F1、验证容差、总 actor token 倍数 1.3–3.0 和训练与测试解码的区别均已更新。四个基准的最终测试都用 greedy decoding，无需为此重跑。

|顺序|工作|建议交付|
|---|---|---|
|立即核对|P1 已有统计|核对 14 个区间，附录报告原始运行、区间和逐会话结果。当前不能引用 8/14。|
|优先实验|P0-A 同题配对故障|检验相同错误下能否随责任来源切换归因目标。|
|优先实验|P0-B 共享冻结库|两种 critic 在同一技能库上预测，用同一份删除结果验证。|
|资源允许时|P0-C 单次编辑、成本分析|检验选对技能是否改善修改收益，补代表性运行的完整成本。|

文末保留作者原始 suggestion。以下是修订后的建议，实验方案均未作为已有结果计入。

## 1. 审稿判断

按 multi-agent credit assignment 论文来审，我会给 **Weak Reject，主要缺口在归因评价**。题目问 Which Agent’s Skill Should Change，主表回答的是五轮后哪个系统 F1 更高。目前有充分理由继续做这个方向，尤其是附录已有两种表面错误相同、修复对象不同的实例。最有价值的增量是让读者能单独检验归因器是否选对了编辑对象。

建议把研究问题收窄为 **当两个 agent 产生同一种最终错误时，比较同题多次执行中的交接信息，能否识别应该修改的 agent 和 skill，并减少误改原本正确的行为？** 限定为固定角色、冻结模型、顺序协作。技能演化提供应用和下游检验。

## 2. 同期工作的边界

|直接相关的工作|它已做到什么|GRSE 需要证明的额外价值|
|---|---|---|
|[MASkills §4.2](https://arxiv.org/html/2609.02094v1) |单轨迹语言 critic 对每个被调用的技能推断未使用时会怎样，已有结构化 agent–skill credit、聚合、编辑和验证|同样轨迹预算下，联合观察是否纠正单轨迹推断的误判？删掉暗示其按出现与否机械分奖的表述。|
|[SkillMAS](https://arxiv.org/abs/2605.09341)|用验证过的轨迹学习效用，联动技能演化和团队结构调整|固定团队内的责任定位。补引并说明为何隔离角色变化。|
|[SkillCome](https://arxiv.org/abs/2609.37128)|同题成组比较，识别关键行为差异，并用双记忆引导演化|完整保留组比较但去掉显式交接归因，检验差距。不能称前人仅比较结果。|
|[SkillCAT](https://arxiv.org/abs/2606.13317)|同任务成功与失败配对提取证据，回放评估补丁|比较最优与最差两条轨迹和四条联合诊断，尤其看有多个失败模式时的定位。|
|[CANTANTE](https://arxiv.org/abs/2605.13295)|同题对比多个联合 prompt 配置，分解到各 agent 的更新信号|GRSE 固定配置观察行为变化，再细化到具体技能。固定配置也意味着缺少直接干预。|
|[Agents that Matter](https://arxiv.org/abs/2605.27621)|区分删除 agent 与优化 prompt 等不同干预下的贡献，比较 LOO 和组合方法|明确定义要预测的是删除收益、修改收益还是失败来源。三者可能不同。|
|[C3](https://arxiv.org/abs/2603.06859)|对共享上下文团队替换消息并续跑，估计消息贡献|用于校验交接信息的影响。消息有用不自动说明某个技能有用。|
|[SkillSV](https://arxiv.org/abs/2608.04562)|对固定技能内部单元做结构感知估值，考虑上下文长度|在团队中校验特定 agent 的整条技能，加入等长替代敏感性测试。|

相关工作建议先写团队归因，再写技能演化，最后写对比反馈。压缩通用 memory 综述。区分原作复现与借鉴机制的消融，尤其不要将自制的扁平 critic 当作原版 SkillCome。

## 3. 现有证据能支持到哪一步

|问题|当前证据|评判与修改|
|---|---|---|
|组比较有额外价值吗？|LoCoMo Qwen，完整方法减 G=4 独立归因，multi-hop +2.7、temporal +2.2、open-domain −0.2、single-hop −1.7 F1。HotpotQA 仅 +0.3。|有条件支持。正文已限定为 multi-hop 和 temporal。建议把 “only” 改为这两个类别中观察到的均值差。用交接依赖程度解释异质性时，须单独测量依赖。|
|结构化诊断有效吗？|multi-hop 从 G=1 的 51.5 到完整 53.4；相同 G=4 去掉结构仍有 53.0，single-hop 去结构反而从 59.1 到 64.7。|不能将 46.7→51.5→53.4 当作可加的纯组件效应。分别移除诊断字段、引用校验和修复重试，统计被拒绝的有效修改。|
|识别有害技能吗？|LoCoMo single-hop，3 条有害技能各跑 3 次，负号 9/9 对 4/9。双方都识别 complete sentence，差距来自 latest session 与 verbatim guard。|直接证据最强，但只有 3 种负例，且是跨题聚合后的符号。补按题的责任定位和独立干预。63.4±4.0 高于 62.0 只是均值。|
|检索真的改善吗？|Gemma LoCoMo 的拒答转正确中，GRSE 有 8/151 无引用，MASkills 为 24/124。|引用存在不等于证据支持答案。统计 gold evidence recall、交接前后证据保留率、给定充分证据时的答对率。按 conversation 和 run 分开报。|
|验证通过能证明归因正确吗？|每次换整份 agent 库，H=1，容忍 0.02 或 0.03，各自通过再合并。|只能说过滤了一部分低分候选。补合并前后分数和单技能干预。|

特别值得强调的是，**最强的植入技能证据出现在等预算组比较没有优势的 single-hop**。两个实验初始库不同，结果可以同时成立。先在同一植入库上跑独立归因与去结构版本，再判断识别提升来自哪里。

## 4. 归因实验方案

### P0-A  在相同最终错误下检验跨 agent 定位

把 7_2_robustness.tex 的两则案例并排放在首页。左边检索只拿到问题所在轮，漏掉下一轮的 Matt Patterson，右边证据已经足够，verbatim guard 仍导致拒答。两边都输出 not mentioned。可用同一问题构造配对版本，原案例须保留为不同实例。

1. 从 LoCoMo 和 PhantomWiki 的独立诊断集取样。先在开发集确定规则，最终评测集不参加演化或 gate。每题保留无故障版本，分别只植入检索漏查、检索到但交接时漏传、充分证据下错误拒答。再加工具异常、无须改技能和双故障。两 agent 架构里前两类都可能属于 Agent 1，因此同时考验 agent 和 skill 两级定位。
2. 记录工具返回、交接文本和最终答案。植入不等于触发。预先定义触发条件，分别报告全部样本、确实触发样本和最终症状相同的配对子集。对无法自动判断的样本做双人盲标。保持两侧候选数量平衡，每个 agent 放多个貌似相关的干扰技能，隐藏技能名中的答案提示。
3. 分开建立两种标签。直接改写工具返回或交接文本，只能标注故障位置及应否编辑。要评价具体技能，需植入明确归属的技能，并确认执行中触发了目标行为。外部工具失败单列为 no edit。检查故障注入标记、模板和技能名称是否泄露答案。
4. 冻结同一批轨迹，比较七种设置。两条固定规则分别总选上游和总选下游，其余为 MASkills 单轨迹、四条独立归因后按题汇总、遮挡交接内容的组 critic、去结构的 GRSE、完整 GRSE。单轨迹样本按预定规则选取。遮挡时检查下游输入中是否仍有交接副本。可选增加只读技能文本的对照。统一候选和无编辑选项，记录调用次数。
5. **主要指标为配对归因准确率（PAA）**。同一题的 A 版因漏检而合理拒答，B 版因证据充分却拒答。分别给 critic，两版的责任 agent 都判对才记 1。分母是两侧均触发且症状相同的有效题对，报告有效题对数、总题数和覆盖率。仅增加对某个角色的偏好无法提高两侧同时判对的比例。
6. 补报 agent macro-F1、两方向误责率、无故障误改率、拒判率及双故障集合 F1。只在技能真值可核实的样本上报联合 (agent, skill) Top-1。预先固定排序和并列规则，需编辑但未输出计为漏检。

### P0-B  在自然学出的技能上用干预检验 utility

**建议先缩小任务范围，保留所选库中的全部技能。** 只评估被 critic 判为最有害的技能会引入选择偏差，也无法可靠评价排序。

|维度|首轮建议|
|---|---|
|任务与 actor|Qwen3.8，LoCoMo multi-hop、temporal、single-hop 和 PhantomWiki|
|快照|两种方法各 2–3 次运行，选第 2、5 轮保存的库并重新打分，植入库作补充|
|样本|每个设置尽量留出 50–100 题，先确认实际可用题量。诊断用题和评估删除效应的题分开，避免复用训练、调参和 gate 所用题目。若使用既有测试集子集，标为事后探索分析。|
|噪声|先小规模试跑，随机采样下每条件重复 2 次，按预定噪声阈值增至 4 次。若使用确定性 greedy，重复相同输入不能估计题目抽样误差。|

**共享库交叉评价。** 对每份 MASkills 库和 GRSE 库，都运行两种 critic。固定同一批轨迹，MASkills 逐条评价后按题聚合，GRSE 联合评价。将这一对照标为匹配轨迹的变体，另列原生单轨迹结果。每个库和技能的删除效应只测一次，供各预测器共用。保存库来源、运行编号、轮次、编辑前后状态、agent、skill ID、内容哈希与解码参数。旧 utility 只能对齐产生该分数时的技能版本。

**符号与代码一致。** 定义 Δ(i,k) = 平均[R(K) − R(K 去掉 i 的 k)]，对应 evaluate_skill_ablation 的 mean_delta。Δ 为负表示删除有益。按库比较 Spearman(u, Δ)、符号一致率和预测最有害技能的删除获益（−Δ）。报告未评分技能比例，缺失值不直接记零。预先确定近零区间，单列不确定项。技能过少或分数恒定时相关系数不可解释，列出有效库数和逐技能结果。删除后重新路由测到的是系统总效应。

对 Agent 2，可固定 Agent 1 的交接再改其技能。对 Agent 1，须重跑检索和后续回答。另做仅替换交接证据再续跑的测试，判断瓶颈是否在信息传递。若存在工具状态，保存相应快照。**删除收益只验证是否保留，不能直接验证应当怎样改。**

### P0-C  在同一编辑预算下检验选择价值

在每个快照由同一编辑器给各候选生成一个固定修改，候选池加 no-op，所有选择器共用。各方法只选一个目标，单独应用并在留出集计算 ΔF1、原本正确变错的比例和相对最佳候选的 regret。可用 K00、K10、K01、K11 表示不改、只改上游、只改下游、都改。报告交互项 S11−S10−S01+S00 和各自通过但合并失分的比例。选择上限与最终评分使用不同样本，避免挑最大值带来的乐观偏差。若预算有限，先在少量快照跑这一实验，不必重训四个基准。

### P1  分离预算与机制

- 已核对[公开仓库 ff5817c](https://github.com/yananma1029/GRSE-Skills/tree/ff5817c1035ed68c6919fd891e64e8f235fe58f0) 的主实验脚本与配置。四个基准上，两种方法最终测试均采用 greedy decoding。主表可以直接比较最终库的表现。LoCoMo 和 PhantomWiki 上 GRSE 的训练 rollout 采用服务端默认采样，验证时切换为 greedy，MASkills 的对应 runner 全程 greedy。HotpotQA 和 MuSiQue 的训练中验证保留训练设置，最终另以温度 0 评分。本轮已修正 7_1_implementation.tex 的超参数段落和表注。

- [GRSE/trainer.py](https://github.com/yananma1029/GRSE-Skills/blob/ff5817c1035ed68c6919fd891e64e8f235fe58f0/GRSE/trainer.py#L157-L182) 中 independent_rollouts 拆成四个单轨迹组，匹配 actor rollout 数，但 critic 调用次数和反馈条数可能不同。可在同一冻结库上复用一份轨迹并按题聚合。该文件的 evaluate_skill_ablation 已返回 full − masked，可直接比较 u 与 mean_delta。该函数默认沿用调用时的 actor 设置，复现实验时需显式记录。
- 同一 G=4 输入分别给 reward、reward 加 rank、reward 加标准化 advantage。advantage 是 reward 向量的确定函数，若相当，把创新集中在交接对比。等分组分全对、全错、同分部分正确。统计含满分对照的比例、无满分假设转为编辑的比例。过滤等分组时控制剩余题量。
- 按任务输入权限分层。HotpotQA 和 MuSiQue 的下游可直接看到原始段落，LoCoMo 和 PhantomWiki 更依赖上游。做同题下游可见与不可见原文的配对比较，或用独立回放估计遮挡交接造成的降分，再看联合归因收益是否随依赖程度增加。数据集名称和 hop 数都不能单独充当交接依赖的标签。
- P0-A/B 保留调用、耗时和解码日志。成本分析可先选一个代表性基准，统计 GRSE、MASkills 和独立归因的 actor、critic、optimizer 输入输出 token、重试和墙钟时间，注明覆盖范围。无需为此重跑所有主实验。

### P1 统计复核与论文呈现

**待核实。** 本地未找到 paired.py 和 paired.json。按文末清单逐项计数得到下表，原笔记写的是 8/6。下表仅复核清单，尚未重算置信区间。

|基准|列为不含 0|列为包含 0|
|---|---:|---:|
|HotpotQA|1|1|
|MuSiQue|1|1|
|LoCoMo|4|4|
|PhantomWiki|1|1|
|合计|7|7|

1. 用未舍入上下限判断区间是否跨零，优先查 PhantomWiki Gemma 的 −0.0。差值从原始均值相减后统一舍入，复核 MuSiQue Qwen 的 +5.7/+5.8 和 PhantomWiki Qwen 的 +4.3/+4.2。附录分列按题和按会话区间，标明主分析口径。14 个逐项区间若未校正多重比较，避免据此宣称整体显著。
2. 先在每道共同测试题上分别对各方法的三次运行取均值，再对题目差值做配对 bootstrap。该区间以已训练出的库为条件。另报每次原始分数与均值 ± SD。可在两种方法内独立重采样运行，再配对重采样题目做敏感性分析。仅三个运行时谨慎解释，保留 MuSiQue Qwen 中 MASkills 的 60.1。
3. MASkills 的重复编号不构成匹配种子。跨运行胜率为九个组合中 GRSE 严格胜出的比例，另报平局。九次比较共用六次运行，不能当作九个独立样本。LoCoMo 按会话整体重采样并保留原指标权重，逐会话列出差值，区分“不低于”和“严格胜出”。每类只有 5–6 个会话。
4. 主文简述稳定性和例外，附录给完整表。统计核实前避免引用显著设置数。

## 5. 方法与文字的具体修改

1. 0_main.tex 和 1_introduction.tex。保留题目。首段用同症异因，第二段承认已有 agent–skill credit 和组对比，第三段说明固定库下跨执行观察到什么。把 9/9 写明为 three harmful skills across three runs。引言所说连续三轮提高效用与附录 Case 2 在第二轮合并的记录需对齐。
2. 3_method.tex 第 28、47、79 行。用 observed behavioral differences、reference consistency、validation filtering。固定库无法排除两个 agent 同时变化，引用校验只证明步号、角色和分数合法。检查器要求所有引用属于被归因者，难以表示跨 agent 关系。建议将责任目标与证据来源分开，允许同时引用发送者输出和接收者动作，分别校验时间顺序与消息对应。增加 evidence sufficient / insufficient / uncertain，并在上下游同时变化时允许拒判或续跑。
3. 归纳模式按 (i,z,k,a) 聚合时，induce 的 k 为空且 a 固定，同一 agent 的不同缺失能力容易合并。先按缺失能力或交接环节细分，再统计独立题数。说明 3_algorithm.tex 中 B、低分组和结构化模式的优先级，以及全成功组能否诱导新技能。
4. 仍需收窄的四处主张如下。归因实验完成后，再按结果决定是否加强结论。

|位置|建议英文替换|
|---|---|
|0_main.tex 摘要，避免将 MASkills 描述成按出现分奖|Single-trajectory critics must distinguish skills that influenced the outcome from those that were merely present during execution.|
|4_experiment.tex 第 100–102 行，删去 “add up” 和纯组件解释|On LoCoMo multi-hop, single-rollout GRSE scores 51.5 F1 versus 46.7 for MASkills. Both the critic and training decoding differ. With four rollouts, joint and independent credit score 53.4 and 50.7 F1, respectively.|
|3_method.tex 第 79 行，验证门槛不能保证归因正确|We evaluate each candidate library against the same pre-update team and reject it if the validation score drops beyond the specified tolerance.|
|6_conclusion.tex，保留稳健性观察|On LoCoMo single-hop, GRSE assigns negative utility to all three planted harmful skills in each of three runs.|

5. 可直接替换的英文定位段落如下。

> A retriever that misses a relevant turn and a reasoner that rejects sufficient evidence can produce the same final answer. The two failures call for different skill edits. We study whether comparing handoffs across repeated executions of the same question helps a critic distinguish these cases. GRSE holds the team and skill libraries fixed during sampling, links proposed edits to agent-owned skills and cited execution steps, and aggregates these proposals across questions.

## 6. 五项自审

|问题|当前判断|达到投稿要求的证据|
|---|---|---|
|贡献能否区别于 MASkills 与 SkillCome？|需加强|联合归因在同轨迹输入下减少误责。|
|写作是否精确？|需修改|明确观察、引用检查、干预各自能证明什么。|
|任务收益是否可靠？|最终测试解码一致|保留反例，补逐运行差值，分开报告训练探索和归因方式的影响。|
|评价是否回答标题？|需新实验|按题定位、自然技能删除和单次编辑收益。|
|方法是否真正利用交接？|需新实验|交接遮挡或替换、跨角色证据与合并更新检查。|


---

## 附录　作者原始建议（保留原文，统计口径以第 4 节核实清单为准）

My suggestion:
## P1 纯分析结果

脚本是 `experiments/review_p1_20261222/paired.py`，结果存在 `paired.json`。每次运行的分数和表格均值对得上，只有两处差 0.1，是四舍五入造成的。

- **配对差的 95% 置信区间：** 按题重采样的 bootstrap，LoCoMo 另外按会话做聚类 bootstrap。
  - 不含 0(差异显著)的有 8 个设置：
    - HotpotQA Qwen +3.1；
    - MuSiQue Qwen +5.7；
    - LoCoMo multi-hop，两个 actor 都显著(+6.7、+3.2)；
    - LoCoMo temporal Gemma +6.0；
    - LoCoMo single-hop Gemma +7.4；
    - PhantomWiki Qwen +4.3。
  - 包含 0 的有 6 个设置：
    - LoCoMo temporal、open-domain、single-hop 的 Qwen；
    - HotpotQA、MuSiQue 的 Gemma；
    - LoCoMo open-domain Gemma(+6.6，但区间 [−1.3, +14.6] 很宽)；
    - PhantomWiki Gemma(下限正好是 −0.0)。
- **9 组运行配对比较：** MASkills 不设种子，按编号一一配对没有意义，所以我把三次 GRSE 和三次 MASkills 两两比较，共 9 组。HotpotQA Qwen、LoCoMo multi-hop Qwen 和 Gemma temporal 是 9/9，最低的 LoCoMo temporal Qwen 和 MuSiQue Gemma 是 5/9。MuSiQue Qwen 有一次 MASkills 运行只有 60.1，均值差受它影响较大。
- **LoCoMo 逐会话：** Gemma 的 single-hop 和 temporal 在 6/6 个会话里 GRSE 都不低于 MASkills。Qwen 的 multi-hop 是 5/6，temporal 只有 2/6。每个类别只有 5–6 个测试会话，按会话算的区间只能做粗略参考。

这些结论比正文目前写的要保守。是否写进论文、怎么写，等你看过再定。

## P0-B 简化版和完整版的区别

| | 简化版 | 完整版 |
|---|---|---|
| 技能范围 | 预测最有害的少数几条和一部分中性技能 | 每个 checkpoint 的全部技能，或预先分层抽样 |
| 设置 | LoCoMo 几个类别加 PhantomWiki，一个 actor、一次运行 | 四个基准、两种方法、两个 actor，可能还要覆盖三次运行 |
| 噪声估计 | 每次删除跑 1–2 遍 | 每次删除重复约 4 遍，先用重复运行算出"接近 0"的区间 |
| 题目 | 测试集的一部分 | 没参与训练和打分的独立题目 |
| 能支持的结论 | "预测最有害的技能删掉后确实提分" | utility 和删除效果的 Spearman 相关、符号一致率，可以写成一般结论 |

完整版大约要几百次删除评测，算力是简化版的 5–10 倍。用 002、003 和集群一起跑，大约一周以内，但我还没实测吞吐，这只是估计。

## 要不要记录耗时

P0-A、P0-B 都是固定技能库后的评测，不是训练方法之间的比较，论文里不需要报耗时。我会在日志里顺带记下每个任务的耗时。唯一需要专门记录开销的是 P1 里 critic 和 optimizer 的 token，那要加日志再跑一轮训练。

## 机器

已记下：这些实验可以在 002、003 和集群上一起跑。MuSiQue 相关的仍放在 rohpc。在 002、003 上我会用单独的目录，只用空闲的 GPU。

## P0-A 下一步

1. 先看 LoCoMo 和 PhantomWiki 轨迹里工具返回、交接文本的格式，写故障注入：检索漏查、交接漏传、证据充分却拒答，再加工具异常、无故障、双故障。
2. 在开发集上定好"故障是否真正触发"的自动判断规则，判断不了的样本留给你们标注。
3. 冻结轨迹后跑七种左右的 critic 设置，算 agent 级和 (agent, skill) 级定位准确率、误怪另一个 agent 的比例、无故障时的误改率。
