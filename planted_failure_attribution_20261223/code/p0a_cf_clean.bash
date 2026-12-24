#!/bin/bash
# P0-A A' development re-run with clean critic inputs (no task.evidence), plus the same-critic single-rollout
# control and the line-id sensitivity.   usage: p0a_cf_clean.bash <port>   outputs: work_p0a_cf/dev/critics_clean/
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
md5sum p0a.py p0a_cf.py p0b.py
python p0a_cf.py critics --url http://localhost:$1/v1 --split dev --workers 8
python p0a_cf.py critics --url http://localhost:$1/v1 --split dev --workers 4   # retry anything that failed
python p0a_cf.py report --split dev
echo "$(date '+%F %T') p0a_cf_clean finished"
