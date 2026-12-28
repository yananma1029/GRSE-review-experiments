#!/bin/bash
# ARR control phase 1, steps B2-C: build pairs (Agent-2 re-answers only), offline audit and critic-input
# rendering (no request), exports, two blind review sheets.  No critic is called (critics subcommand refuses).
# usage: phase1_build.bash <port>     outputs: work_p0a_cf/eval/
set -eu
cd /media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
export P0A_CF_WORK=/media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228/work_p0a_cf P0B_WORK=/media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228/_p0b_work
echo "$(date '+%F %T') start host=$(hostname) port=$1"
md5sum p0a.py p0b.py p0a_cf.py work_p0a/questions.json work_p0a/conditions.json
python p0a_cf.py check_sources --split eval
python p0a_cf.py build --split eval --url http://localhost:$1/v1
echo "$(date '+%F %T') build finished"
python p0a_cf.py audit --split eval
python p0a_cf.py render --split eval --save-prompts
python p0a_cf.py export --split eval
python p0a_cf.py review --split eval --round 2
echo "$(date '+%F %T') phase1 build/audit/export/review finished"
