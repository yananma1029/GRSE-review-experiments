#!/bin/bash
# P0-B: the last four LoCoMo libraries (moved back from the cluster queue on 2026-12-23), then repair.
# Client timeout 3600 s; 32 workers.   usage: p0b_finish.bash <port>
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
python p0b.py worker --url http://localhost:$1/v1 --site media --workers 32 \
  --only lc2_grse_r3_it2 lc2_mask_r3_it2 lc4_grse_r3_it2 lc4_mask_r3_it2
python p0b.py repair --url http://localhost:$1/v1 --site media --workers 8
