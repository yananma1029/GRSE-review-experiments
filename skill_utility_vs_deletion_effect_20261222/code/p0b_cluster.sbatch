#!/bin/bash
# P0-B on the cluster: one A100 per task, its own Qwen3.8-27B server (TP 1), then a worker that
# claims the libraries of site "cluster" (PhantomWiki) in work/libraries.json.
#   cd <bundle>/experiments/p0b_20261222 && sbatch --array=0-5 p0b_cluster.sbatch
#SBATCH --job-name=p0b
#SBATCH --partition=gen-a100.p
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=16
#SBATCH --mem=128G
#SBATCH --time=48:00:00
#SBATCH --output=logs/slurm_%A_%a.out
set -u
cd "${SLURM_SUBMIT_DIR}"
i=${SLURM_ARRAY_TASK_ID:-0}
source /rodata/mi2c/banerjeei/m350052/miniforge3/bin/activate grse
export HF_HOME=/rodata/mi2c/banerjeei/m350052/hf_cache
export SSL_CERT_FILE=${SSL_CERT_FILE:-$HOME/certs/ca-bundle-zscaler.pem} REQUESTS_CA_BUNDLE=${SSL_CERT_FILE:-$HOME/certs/ca-bundle-zscaler.pem}
export HF_HUB_OFFLINE=1 OPENAI_API_KEY=EMPTY PYTHONUNBUFFERED=1 MASKILLS_LLM_TIMEOUT=600
ulimit -u $(ulimit -Hu) 2>/dev/null || ulimit -u 65536
PORT=$((19900 + i)); VLOG=logs/vllm_${SLURM_JOB_ID}_${i}.log
export VLLM_CACHE_ROOT=${TMPDIR:-/tmp}/vllm_cache_${SLURM_JOB_ID}_${i}; mkdir -p "$VLLM_CACHE_ROOT"
start_vllm() {
  PYTHONFAULTHANDLER=1 NCCL_P2P_DISABLE=1 VLLM_USE_FLASHINFER_SAMPLER=0 \
  vllm serve Qwen/Qwen3.8-27B --host 127.0.0.1 --port $PORT --served-model-name Qwen/Qwen3.8-27B \
    --max-model-len 65536 --tensor-parallel-size 1 --disable-custom-all-reduce \
    --gpu-memory-utilization 0.9 --default-chat-template-kwargs '{"enable_thinking": false}' >> "$VLOG" 2>&1 &
  VLLM_PID=$!
}
trap 'pkill -P $VLLM_PID 2>/dev/null; kill $VLLM_PID 2>/dev/null' EXIT
READY=0
for attempt in 1 2 3; do
  echo "$(date '+%F %T') vLLM start attempt $attempt" | tee -a "$VLOG"
  start_vllm
  for _ in $(seq 1 120); do
    curl -s -m 3 localhost:$PORT/v1/models | grep -q '"id"' && { READY=1; break; }
    kill -0 $VLLM_PID 2>/dev/null || break
    sleep 10
  done
  [ $READY = 1 ] && break
  pkill -P $VLLM_PID 2>/dev/null; kill $VLLM_PID 2>/dev/null; sleep 20
done
[ $READY = 1 ] || { echo "vLLM not ready"; exit 1; }
python p0b.py worker --url http://localhost:$PORT/v1 --site cluster --workers 48
