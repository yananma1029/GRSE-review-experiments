#!/bin/bash
# P0-B worker on pxqlam002a/003a:  bash p0b_worker.bash <port>
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
python p0b.py worker --url http://localhost:$1/v1 --site media --workers 48
