# 审稿补充实验：服务器位置与操作说明

本文件只在私有仓库 GRSE-review-experiments 里，因为有内部主机名和路径；不要复制进公开的 GRSE-Skills。

## 1. 各实验在哪里

| 实验(GitHub 目录名) | 原始结果目录 | 跑在哪 |
|---|---|---|
| P1 显著性分析 `paired_significance_tests_20261222` | rohpc `/rodata/mi2c/banerjeei/m350052/grse_p1_bundle/experiments/review_p1_20261222/` | 纯分析，已完成 |
| P0-B 技能 utility vs 删除效果 `skill_utility_vs_deletion_effect_20261222`：LoCoMo 32 个库 | 003a/002a 共享盘 `/media/Datacenter_storage/yanan/grse_p0b_20261222/work/libs/<库ID>/` | 002a、003a 各两个 vLLM 服务(端口 19880、19881) |
| P0-B：PhantomWiki 12 个库 + LoCoMo lc2/lc4 的 r3_it2 共 4 个库 | rohpc `/rodata/mi2c/banerjeei/m350052/grse_p1_bundle/experiments/p0b_20261222/work/libs/<库ID>/` | 集群 gen-a100.p(作业 4761180 已完成；4765786 = 4 个 LoCoMo 库 + 补跑) |
| P0-A 植入故障归因 `planted_failure_attribution_20261223` | 003a 共享盘 `/media/Datacenter_storage/yanan/grse_p0b_20261222/work_p0a/{dev,eval}/` | 003a 端口 19880 |

库 ID 和可读名称的对照：`lc1`=locomo-multihop、`lc2`=locomo-temporal、`lc4`=locomo-singlehop、`pw`=phantomwiki；`grse`/`mask` = 由 GRSE / MASkills 训练得到的库；`r1-3` = 训练 run；`it2`/`it5` = 第 2 轮 / 第 5 轮(最终)。例：`lc4_grse_r1_it5` → `locomo-singlehop__grse-trained__run1__iter5`。

每个库目录：`rollouts/`(诊断轨迹)、`grse_credit/`、`mask_credit/`(两个 critic 的打分)、`delete/`(删技能评测)、`*.done`(阶段完成标记)、`timing.jsonl`。超时的 critic 输出被移到同级的 `work/timeout_quarantine/`，不删除。

## 2. 启动脚本

002a/003a(目录 `/media/Datacenter_storage/yanan/grse_p0b_20261222/`)：
- `p0b_server.bash <GPU> <端口>`：启动 vLLM 服务(先检查 GPU 空闲)
- `p0b_worker.bash <端口>`：P0-B 主任务；日志 `logs/worker_<机器>_<端口>.out`
- `p0b_repair.bash <端口> <worker进程号>`：等主任务结束后补跑超时；日志 `logs/repair_<机器>_<端口>.out`
- `p0a_dev.bash`(rollout，已完成)、`p0a_dev2.bash`(critic + 报告，在跑)；日志 `logs/p0a_dev.out`、`logs/p0a_dev2.out`
- 待跑：P0-A 最终评测集，命令同 p0a_dev2.bash，但先跑 `python p0a.py rollouts --split eval`，并把 `--split dev` 换成 `--split eval`

集群(目录 `/rodata/mi2c/banerjeei/m350052/grse_p1_bundle/experiments/p0b_20261222/`)：
- `p0b_cluster.sbatch`(第一轮，PhantomWiki)、`p0b_cluster2.sbatch`(第二轮)；日志 `logs/slurm_*.out`、`logs/slurm2_*.out`

## 3. 怎么看进度

```bash
# 每个库完成了哪些阶段(四个都有 .done 即完成)
cd <结果目录>/work; for d in libs/*/; do echo "$d $(ls $d/*.done 2>/dev/null | xargs -n1 basename | tr '\n' ' ')"; done
# 还有多少超时的 critic 调用(全部为 0 才算补跑完成)
python3 scan_to.py work
# 集群
squeue -u $USER; sacct -j 4765786 -X
```

## 4. 全部跑完后：导出到本仓库

```bash
T=/rodata/mi2c/banerjeei/m350052/GRSE-review-experiments/tools
# (1) 在 003a 上导出 LoCoMo 部分(输出到共享盘)，再拷回 rohpc
python $T/export_run_outputs.py skill_utility --work /media/Datacenter_storage/yanan/grse_p0b_20261222/work --out <共享盘临时目录>/skill_utility
# (2) 在 rohpc 上导出集群部分，到同一个输出目录(脚本会合并，并检查两边的题目和对话一致)
python $T/export_run_outputs.py skill_utility --work /rodata/.../p0b_20261222/work --out /rodata/mi2c/banerjeei/m350052/GRSE-review-experiments/skill_utility_vs_deletion_effect_20261222
# (3) P0-A
python $T/export_run_outputs.py planted_failure --work /media/Datacenter_storage/yanan/grse_p0b_20261222/work_p0a --out /rodata/mi2c/banerjeei/m350052/GRSE-review-experiments/planted_failure_attribution_20261223
```
导出后单个文件都只有几 MB，全部约 200 MB，在本仓库里 git 提交后推送即可。

## 5. 已知问题和处理

- 2026-12-23：服务器并发太高，导致长 critic 请求超过 600 秒超时上限。MASkills critic 超时会返回空打分，看起来和"没有打分"一样。处理：`p0b.py repair` 和新版 `p0a.py` 会识别超时，补跑时用 3600 秒上限。详细记录见 `grse_p1_bundle/logs/paper_provenance_20261209.md`。
- 设计文档：`grse_p1_bundle/experiments/p0a_design_20261222.md`(已复制为 design.md)。
