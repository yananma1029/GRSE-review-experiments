#!/bin/bash
# P0-A version 2 pilot: 10 dev questions x 6 conditions x 5 rollouts on one 002a/003a server, then critics.
# usage: p0a_pilot.bash <port>      outputs: work_p0a_v2/pilot/
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=3600
ulimit -u $(ulimit -Hu) 2>/dev/null || true
md5sum p0a.py p0b.py
python p0a.py prep
python p0a.py rollouts --url http://localhost:$1/v1 --split pilot --workers 16
echo "$(date '+%F %T') rollouts done; trigger report:"
python p0a.py report --split pilot
python p0a.py critics --url http://localhost:$1/v1 --split pilot --workers 8
echo "$(date '+%F %T') critics done; full report:"
python p0a.py report --split pilot
echo "$(date '+%F %T') pilot finished"
