#!/bin/bash
# Help a P0-B library that a worker is still on: run one of its later phases ahead on a free server.
# usage: p0b_assist.bash <port> <lib> mask_credit|delete
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
if [ "$3" = mask_credit ]; then python p0b.py mask_credit --lib $2 --url http://localhost:$1/v1 --workers 16
else python p0b_delete_only.py --lib $2 --url http://localhost:$1/v1 --workers 32; fi
echo "$(date '+%F %T') assist $3 $2 finished"
