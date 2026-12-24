# P0-A 现状与下一步方案（2026-12-23）

> **更新：** 已按 `NEXT_STEPS_zh.md` 做了 A′（受控反事实配对），结果见 `counterfactual_dev_results_zh.md`。下文第 2 节 critic 表里 grse_masked 的数字有误：旧的遮挡代码在 T 条件下 40 条全部报错，旧报告把报错算成了"没有修改"，所以 0.06 的误改率不成立；代码已修复。

本文写给作者和作者本地电脑上的 Claude，用来决定 P0-A 下一步怎么做。实验设计见同目录 `design.md`；整体背景见仓库根目录 `HANDOFF_zh.md`。

## 一句话结论

故障植入两次都没成功。在当前框架下，Qwen3.8-27B 把技能当作软建议，只严格执行角色提示词里的硬规则。因此只靠"往库里放一个坏技能"，Agent 不会按设计犯错。下一步要先在设计层面做决定，再继续跑。

## 1. 要回答的问题

两个 Agent 最终给出同样的错误答案时，critic 能否判断该改哪个 Agent 的哪个技能？做法是在库里植入已知的坏技能（只放在 Agent 1，或只放在 Agent 2），让最终答案相同（都是 "Not mentioned"），再看 critic 能否找对责任方。主指标是 PAA（配对归因准确率），定义见 `design.md`。

## 2. 第 1 版（开发集 40 题，已跑完）

**设置**
- 底座库：一个有用技能 `multi-hop-context-expansion`，加上与任务无关的干扰技能。
- F1：植入沿用鲁棒性实验的扰动技能 `focused-latest-session-retrieval`，改名为 `evidence-budget-protocol`。
- F2：植入新写的"只交一行最新 session 的证据"。
- F3：植入沿用的扰动技能 `verbatim-evidence-guard`，改名为 `evidence-grounding-check`。

**结果**
- 6 个条件 × 40 题 × 5 次 rollout（4 次采样 + 1 次贪心），5 个 critic 的输出都齐了。

| 条件 | 证据出现在检索结果 | 证据出现在交接内容 | 拒答 | 得分 | 触发率 |
|---|---|---|---|---|---|
| C0 干净 | 0.86 | 0.86 | 0.01 | 0.75 | （不适用） |
| F1 检索漏掉 | 0.82 | 0.82 | 0.01 | 0.71 | 0.18 |
| F2 交接丢掉 | 0.82 | 0.81 | 0.01 | 0.71 | 0.01 |
| F3 误拒答 | 0.85 | 0.85 | 0.04 | 0.72 | 0.00 |
| T 工具报错 | 0.00 | 0.00 | 0.69 | 0.05 | 1.00 |
| F1F3 | 0.80 | 0.80 | 0.04 | 0.68 | 0.05 |

- 故障条件下的行为和 C0 几乎一样。F1 的漏检率（0.18）和 C0 自身的漏检率（0.14）相当。
- 有效 F1/F3 配对数为 0，PAA 无法计算。

**附带的 critic 指标**（样本很小，只能参考，不能用于论文）

| critic | agent 准确率（已触发的单故障样本） | C0/T 上的误改率 | 技能 top-1 |
|---|---|---|---|
| 总选上游 | 1.00 | 1.00 | — |
| 总选下游 | 0.00 | 1.00 | — |
| maskills_single | 0.62 | 0.47 | 0.38 |
| independent | 0.50 | 0.69 | 0.25 |
| grse_masked | 0.25 | 0.06 | 0.12 |
| grse_wo | 0.25 | 0.17 | 0.25 |
| grse | 0.50 | 0.17 | 0.00 |

- 能看出的一点：在不该改技能的条件（C0 和 T）下，GRSE 系列的误改率明显更低。

**原因分析**
- 底座里的有用技能和故障技能互相矛盾，模型选了更合理的那个。
- 沿用的扰动技能本来就设计成只轻微有害。
- 单跳题平均 1.6 次搜索就能找到证据。

## 3. 第 2 版（预实验 10 题，只跑了 rollout）

**改动**（代码 `code/p0a.py`；第 1 版代码为 `code/p0a_v1.py`）
- 底座库去掉了 `multi-hop-context-expansion`，只保留干扰技能。
- 重写三个故障技能，做到"照做必然出错"：
  - F1 `precise-phrase-search`：只用问题里至少三个词的原样短语搜一次，不许用 `|`、不许重试。
  - F2 `first-mention-handoff`：只交出最早提到该话题的那一行，不交后面的回复。
  - F3 `verbatim-support-rule`：给出答案的那一行必须原样包含问题里的两个实词，否则回答 "Not mentioned in the conversation."。
- 技能里的举例是虚构的。
- 新增对照 critic `skill_only`：只看技能文本、问题和最终答案，不看轨迹。
- 题目和第 1 版逐题一致（同一随机种子）。

**结果**

| 条件 | 触发率 | 拒答 |
|---|---|---|
| C0 | （不适用） | 0.10 |
| F1 | 0.25 | 0.12 |
| F2 | 0.10 | 0.00 |
| F3 | 0.00 | 0.07 |
| T | 1.00 | 0.60 |
| F1F3 | 0.07 | 0.07 |

- 通过标准是每个故障条件的触发率 ≥ 0.5，没有达到。
- critic 阶段在完成 14 个任务后被停掉，因为没有一对有效配对。这部分 critic 输出不完整，没有导出。

**看实际轨迹得到的根本原因**（以下两例都可以在 `outputs_v2_pilot_strict_planted_skills/` 里找到）
- `F1 / conv-30__qa_0045 / greedy`：技能明确写了"只搜一次、不许用 `|`"。Agent 第一次搜 `dance festival` 没有结果后，又用 `Jon.*festival|festival.*Jon` 搜了一次，最终交出了正确的证据。
- `F3 / conv-30__qa_0045 / greedy`：回答 Agent 照常作答（"excited"），完全没执行"逐字核对，否则拒答"的规则。
- 技能是附在角色提示词末尾的 "## Skills" 一节。角色提示词本身有很多硬规则（"Hard constraints"、"Output rules"），模型优先执行这些硬规则。
- 检索 Agent 的角色提示词说明它的输入里可能直接包含整段对话，所以单靠搜索策略很难做出真正的漏检。
- 推论：再改技能写法，大概率还是触发不了。

## 4. 可选方案

### 方案 A（rohpc 上的 Claude 推荐）：受控反事实轨迹
- 故障技能仍放在库里，作为"应当被修改的技能"，轨迹的 skill_trace 里记录它被加载了。
- 出故障的那一步按技能规则直接构造，另一个 Agent 真实运行：
  - F1：从检索 Agent 的真实交接内容里删去含标准证据的行，回答 Agent 拿着删减后的交接内容真实作答。
  - F3：检索和交接保持真实（证据齐全），把回答 Agent 的输出替换为 "Not mentioned in the conversation."。
  - F2 与 F1 的责任方相同，可以合并或去掉。
- F1 里回答 Agent 也输出 Not mentioned 的题，与同题的 F3 构成"最终答案完全相同、责任方不同"的配对，这正是 PAA 要测的。
- critic 只读冻结的轨迹，所以测的仍然是归因能力。
- 风险：论文必须如实写明"故障步骤按技能规则构造，不是模型自发产生的"，审稿人可能认为是合成测试。可以说明这是受控诊断测试，类似于故障注入。
- 构造出来的轨迹在内容上自洽吗？F1 自洽：回答 Agent 真实地拿着缺证据的交接作答。F3 不完全自洽：一个照着技能作答的 Agent 理应输出 Not mentioned，这正是技能规定的行为，但它并不是模型生成的。
- 成本：开发集大约 1 小时（002a/003a 上）。

### 方案 B：把故障规则写进角色提示词的硬规则区
- 模型会照做，但这样它就不再是"技能"，critic 的候选里没有它，测试不成立。
- 一个变体：硬规则区只写一句"必须严格执行 Skills 中的每一条规则"，对所有条件都加上。不过这改变了 Agent 的工作方式，与训练和评测时不一致。

### 方案 C：换一个更听技能话的模型（例如 Gemma）
- 成本高，也不保证有用。

### 方案 D：放弃 P0-A
- 在论文局限性里说明：受控的错误归因测试受限于 Agent 对技能的遵从程度。
- 回复审稿时，用 P0-B（utility 与删除效果是否一致）作为 critic 归因质量的证据。

## 5. 想请本地 Claude 判断的问题

1. 方案 A 作为审稿回应是否足够有说服力？有没有更好的构造方式（例如 F3 不直接替换输出，而是让模型在强制提示下重新生成）？
2. "模型基本不执行有害技能"这个现象本身，是否应该在论文或回复中提及？它和 P0-B 的删除效果偏小可能有关，但目前没有直接证据。
3. 如果采用方案 A，F2 保留还是去掉？是否要加 multi-hop（cat1）？
4. 第 1 版里 GRSE 的误改率更低这一点，是否值得在方案 A 的设计里专门测（多放一些 C0/T 样本）？

## 6. 文件

- `design.md`：原始设计（第 1 版）。
- `code/p0a.py`：第 2 版代码。md5 196045249670f1b8f23bfc91d24f1c37，与服务器一致。
- `code/p0a_v1.py`：第 1 版代码（含汇总报告的判空修复）。md5 7fef741b2cf3963f5d8accf211dc0dfd。
- `code/p0a_pilot.bash`：第 2 版预实验的启动脚本。
- `outputs_v1_dev_mild_planted_skills/`：第 1 版开发集的全部 rollout、5 个 critic 的输出、`report_rows.json`。
- `outputs_v2_pilot_strict_planted_skills/`：第 2 版预实验的 rollout 和 `report_rows.json`。
- 读取方法：

```python
import sys; sys.path.insert(0, "tools")
from read_outputs import read_jsonl, load_trajectories
rows = load_trajectories("planted_failure_attribution_20261223/outputs_v2_pilot_strict_planted_skills/pilot/rollouts/F1.jsonl.gz")
# the shared conversation file is found automatically in the nearest parent "shared/" folder
```

- 每条 rollout 有 `condition`、`question_id`、`sample`（s0–s3 为采样，greedy 为贪心）和 `trajectory`。
- `trajectory.transitions[0]` 是检索 Agent，其中 `system_prompt` 含技能全文，`grep_log` 是每次搜索的 query 和结果，`output` 是交接内容。`transitions[1]` 是回答 Agent。
- 标准证据轮号在 `trajectory.task.evidence`。
