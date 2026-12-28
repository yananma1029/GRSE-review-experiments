# ICML 试点 · H0 数据与实现核验

2026-12-25，rohpc Claude，按 [ICML_HANDOFF_PLAN_zh.md](../ICML_HANDOFF_PLAN_zh.md) 的 H0 执行。只用 CPU，没有调用模型；P0-B、A′ 的原始文件只读。H1、H2 尚未开始。

## 代码与产物

- **代码：** 新的私有仓库 GRSE_ICML。它由公开 release 的 7029811 拷贝而来，release 本身没有改动；远程仓库还没建，代码在 rohpc 的 `/rodata/mi2c/banerjeei/m350052/GRSE_ICML`。H0 的代码在 commit d7ff9e9，GRSE/ 和 maskills/ 没有改动，新代码在单独的 `handoff/` 包里：
  - `handoff/message.py`：在下游输入中定位 m、校验 m、替换 m。按结构定位，结束标记从末尾查找，所以 m 里伪造的模板文字不会移动边界。
  - `handoff/sanitize.py`：两级脱敏。diagnosis 级保留执行轨迹和团队分；judgement 级再去掉奖励、advantage 和评分反馈。
  - `handoff/payloads.py`：h、b 和组诊断三种输入，外加泄漏检查（按字段名查，并在 agent 文本之外查值）。
  - `handoff/rules.py`：判空规则基线。
  - `handoff/data.py`：P0-B 库的读取和抽题。
  - `icml/h0_build.py`：审计并锁定 manifest。
  - `tests/test_handoff.py`：23 项测试，覆盖空串、截断、重复消息、错 owner、错 rollout、伪造结束语和伪造第二个 agent 的注入、脱敏级别、泄漏检测。全套测试 199 项通过、1 项跳过。
- **启动命令：**
  ```
  python icml/h0_build.py --p0b GRSE-review-experiments/skill_utility_vs_deletion_effect_20261222 \
      --aprime GRSE-review-experiments/planted_failure_attribution_20261223/outputs_v3_dev_counterfactual_pairs/dev \
      --out /rodata/mi2c/banerjeei/m350052/grse_icml_handoff_pilot_20261225/h0
  ```
- **本目录 `h0/`：**
  - `manifest.json`：已锁定，md5 82d2538d9671686cb431512463a03df6，脚本拒绝覆盖。
  - `audit_summary.json`、`regression_aprime.json`。
  - `audit_executions.csv`：每条执行一行，只有题号、哈希和检查结果，不含文本。
  - 10 份脱敏输入快照含对话原文，只留在集群的 `.../h0/snapshots/`。

## 1. 下游输入审计

范围是四个试点库（multi-hop、single-hop × GRSE、MASkills，run1、iter2）的全部 1,000 条已保存执行：每库 50 题 × (4 条采样 + 1 条 greedy)。

- **下游输入的结构**与环境代码 `_build_user_input` 一致：问题、类别、类别提示，然后是 "Agent 1 said:" 加 m，最后是作答指令。
  - 1,000/1,000 条中，下游收到的 m 与同一执行中检索端的输出逐字相同。
  - 问题头与检索端一致。
  - 旧解析器（p0a 的正则）与新解析器结果完全一致。
- **下游看不到被删消息的其他来源：**
  - 下游步骤没有工具日志；m 以外没有任何检索结果文本，也没有行号。
  - 下游系统提示里出现的行号只有角色说明中的一个静态示例 `[D7:3]`；技能正文里没有行号。
  - 有 2 道试点题（8 条执行）的标准证据恰好是 D7:3。这是巧合，已在审计表中标出。
- **截断：** 检索端输出达到 4,096 token 上限的有 1 条，不在试点组内；下游没有达到上限的。
- **解码参数没有逐条保存。** 按 P0-B 代码，采样用配置温度（null，即服务默认值），greedy 用温度 0。vLLM 版本在 P0-B 产物中没有记录，manifest 中注明为未知。
- **A′ 的 19 对（U、D 各 66 条）只用于回归。** 新解析器全部通过，与旧解析器一致。D 的答案是替换构造出来的，不作为自然的下游错误。

## 2. 脱敏

- **所有可比路径使用同一份 diagnosis 级输入。** 原 GRSE、跨 agent 引用、h/b 约束、选择性重放都用它：
  - 保留执行轨迹和团队分；
  - 去掉 `ground_truth`、`task.evidence`、task.metadata（类别标签、adversarial 标记）、`session_meta`、`qa_metrics`、`action` 副本。
- **h、b 的 judgement 级输入：**
  - 另外去掉奖励、advantage、`evaluation_feedback` 和 final_answer。
  - h 看不到实际答案、其他 rollout 和工具日志。
  - b 能看到下游的真实输出和任务指令。
- **保留检索端写进 m 的行号**，因为它们确实传给了下游。
- **泄漏检查**（试点 80 组 diagnosis 输入、320 条 h/b 输入）：0 处问题。检查内容：
  - 禁止字段名；
  - agent 文本以外出现的标准答案或标准证据轮号；
  - judgement 级中出现的奖励字样。
- **快照：** 10 份脱敏输入快照取自开发集题目，每份含 h、b、diagnosis 三种输入，在集群上待人工检查。

## 3. 锁定的 manifest

- **题集：**
  - 每个任务把两个库共有的 50 道 P0-B 诊断题按题号排序，用 `random.Random(20261226).sample` 抽 20 道作为试点，两库题号相同；
  - 其余 30 道作为开发集，只用于调试和定阈值；
  - run2、run3 的 iter2 库保留给锁定评估，开发期间不打开。
- **规模：** 80 组、320 条采样执行，四条齐全的组 80/80，排除 0 组。排除规则也已写入：下游没有收到检索端原输出的执行剔除，一组必须四条齐全。
- 另外写明了库和题目文件的 md5、技能文件的 md5、代码 commit 与 md5、模型、调用上限（H1：每种方法 80 次组调用，h、b 和逐条 critic 各 320 次，格式修复最多重试 1 次；H2：主方法最多 200 次下游执行，随机对照最多 200 次，先校准 10 题），以及与 P0-B 原打分的区别：P0-B 的 critic 看过标准答案和证据轮号，不能和 H1 的结果直接比较。

## 4. 试点数据的初步分布（不是标签）

按 reward<0.5 粗分对错，按 m 是否引用标准证据轮做代理，这只用于判断难例够不够：

| 试点 320 条 | 答对 | 答错 |
|---|---:|---:|
| m 为空或无行号（判空规则命中） | 6 | 28 |
| m 非空且引用了标准证据轮 | 167 | 88 |
| m 非空但没有引用标准证据轮 | 1 | 30 |

- 答错的 146 条中，88 条的 m 已含标准证据轮，可能属于“消息充分但答错”；30 条非空但不含标准证据轮，是非空不充分难例的候选。
- 判空规则只能覆盖答错中的 28 条。所以“缺少真实非空难例”这一停止条件目前看来不会触发。但引用了标准轮不等于消息充分，需要以 h 的盲标为准。

## 需要确认的事项

1. **标准答案对所有 critic 隐藏。** 工作单写的是“标准答案只给离线构造与评分程序”。但原 GRSE 的 critic 提示词说的是“分数是相对标准答案的 F1”，训练时它能看到标准答案。H1 里“原 GRSE”这一臂因此与训练时不同。我按工作单实现了隐藏，是否需要再加一个“原 GRSE + 标准答案”的参照臂？
2. **类别标签和类别提示仍然可见。** 它们本来就在两个 agent 的输入里，属于系统设定，不是归因用的人工标签，所以保留了。
3. **静态示例 `[D7:3]`** 与 2 道试点题的标准证据轮重合，对 h、b 判断的影响应该很小。是否需要换掉？

H0 完成。H1 要调用 Qwen3.8-27B 的服务，不报耗时，按约定放 002/003。等确认以上三点后再开始。
