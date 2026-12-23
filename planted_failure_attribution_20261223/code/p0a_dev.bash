#!/bin/bash
# P0-A development set on pxqlam003a:19880 (shared with a P0-B worker): rollouts, then critics.
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
python p0a.py rollouts --url http://localhost:19880/v1 --split dev --workers 16 && python p0a.py critics --url http://localhost:19880/v1 --split dev --workers 16 && python p0a.py report --split dev
