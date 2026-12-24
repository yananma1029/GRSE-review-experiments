#!/bin/bash
# One-off: re-run the timed-out critic calls of PhantomWiki library pw_grse_r2_it5 on a 003a server, in a
# copy of its cluster work dir (work_pw_repair_20261223); results are copied back to rohpc afterwards.
# usage: p0b_pw_repair.bash <port>
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
export P0B_WORK=/media/Datacenter_storage/yanan/grse_p0b_20261222/work_pw_repair_20261223
ulimit -u $(ulimit -Hu) 2>/dev/null || true
python p0b.py repair --url http://localhost:$1/v1 --site cluster --only pw_grse_r2_it5 --workers 8
echo "$(date '+%F %T') pw repair finished"
