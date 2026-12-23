# wait_server <port>: wait for a vLLM server (30 min), then check thinking is off (Qwen only)
wait_server() {
  for _ in $(seq 1 180); do curl -s -m 3 localhost:$1/v1/models | grep -q '"id"' && break; sleep 10; done
  curl -s -m 3 localhost:$1/v1/models | grep -q '"id"' || { echo "server :$1 not ready"; return 1; }
  echo "$(date '+%F %T') server :$1 ready"
}
qwen_check() {
  python - "http://localhost:$1/v1" <<'PY'
import sys
from openai import OpenAI
r = OpenAI(base_url=sys.argv[1], api_key="EMPTY", timeout=120).chat.completions.create(
    model="Qwen/Qwen3.8-27B", temperature=0, max_tokens=64,
    messages=[{"role": "user", "content": "What is the capital of France? Answer with one word only."}]).choices[0].message.content or ""
assert "</think>" not in r and len(r.split()) <= 3, r[:100]
print("thinking off:", r.strip())
PY
}
