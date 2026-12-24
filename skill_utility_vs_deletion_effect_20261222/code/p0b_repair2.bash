#!/bin/bash
# P0-B repair on a 002a/003a server: wait for the main worker <pid> to exit, then re-run critic calls
# that timed out (client timeout 3600 s, $3 workers; 8 keeps long critic prompts from thrashing the KV cache).   usage: p0b_repair2.bash <port> <worker_pid> <workers>
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
while kill -0 "$2" 2>/dev/null; do sleep 60; done
echo "$(date '+%F %T') worker $2 ended, repair starts"
python p0b.py repair --url http://localhost:$1/v1 --site media --workers $3
