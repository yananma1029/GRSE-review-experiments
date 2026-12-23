#!/bin/bash
# Exclusive Qwen3.8-27B server for P0-B:  bash p0b_server.bash <gpu,gpu> <port>
set -u
cd /media/Datacenter_storage/yanan/grse_p0b_20261222
source /media/Datacenter_storage/yanan/miniconda3/bin/activate qwen3.8
GPUS=$1; PORT=$2
for g in ${GPUS//,/ }; do U=$(nvidia-smi -i $g --query-gpu=memory.used --format=csv,noheader,nounits)
  [ "$U" -lt 2000 ] || { echo "GPU $g in use ($U MiB)"; exit 3; }; done
mkdir -p logs
CUDA_VISIBLE_DEVICES=$GPUS HF_HUB_OFFLINE=1 NCCL_P2P_DISABLE=1 VLLM_USE_FLASHINFER_SAMPLER=0 \
nohup setsid vllm serve Qwen/Qwen3.8-27B --host 127.0.0.1 --port $PORT --served-model-name Qwen/Qwen3.8-27B \
  --max-model-len 65536 --tensor-parallel-size 2 --disable-custom-all-reduce \
  --gpu-memory-utilization 0.9 --default-chat-template-kwargs '{"enable_thinking": false}' \
  > logs/vllm_$(hostname -s)_$PORT.log 2>&1 < /dev/null &
echo "pid $! $(hostname -s):$PORT gpus $GPUS" | tee -a logs/servers.txt
for _ in $(seq 1 180); do curl -s -m 3 localhost:$PORT/v1/models | grep -q '"id"' && break; sleep 10; done
curl -s -m 3 localhost:$PORT/v1/models | grep -q '"id"' || { echo "server :$PORT not ready"; exit 1; }
python - "$PORT" <<'PY'
import sys
from openai import OpenAI
r = OpenAI(base_url=f"http://localhost:{sys.argv[1]}/v1", api_key="EMPTY", timeout=120).chat.completions.create(
    model="Qwen/Qwen3.8-27B", temperature=0, max_tokens=64,
    messages=[{"role": "user", "content": "What is the capital of France? Answer with one word only."}]).choices[0].message.content or ""
assert "</think>" not in r and len(r.split()) <= 3, r[:100]
print("server ok:", r.strip())
PY
