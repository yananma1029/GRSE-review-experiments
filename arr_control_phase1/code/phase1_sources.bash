#!/bin/bash
# ARR control phase 1, step B1: version-1 C0 source rollouts for the 150 eval questions (no critic).
# usage: phase1_sources.bash <port>     outputs: work_p0a/eval/rollouts/C0/ (isolated copy)
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
export P0A_CF_WORK=/media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228/work_p0a_cf P0B_WORK=/media/Datacenter_storage/yanan/grse_p0b_20261222/arr_control_phase1_20261228/_p0b_work
ulimit -u $(ulimit -Hu) 2>/dev/null || true
echo "$(date '+%F %T') start host=$(hostname) port=$1"
md5sum p0a.py p0b.py p0a_cf.py work_p0a/questions.json work_p0a/conditions.json
python p0a_cf.py sources --split eval --url http://localhost:$1/v1 --workers 8
python p0a_cf.py check_sources --split eval
echo "$(date '+%F %T') sources finished"
