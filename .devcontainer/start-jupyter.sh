#!/usr/bin/env bash
# Jupyter server for the local VS Code: the notebook file stays on the laptop, the kernel (Spark driver) runs here.
# Token lives in ~/.jupyter_token (created once, sent from the laptop by codespace.ps1). Safe to re-run.
ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
export SPARK_PRACTICE_ROOT="$ROOT"
TOKEN_FILE="$HOME/.jupyter_token"
[ -s "$TOKEN_FILE" ] || python -c "import secrets; print(secrets.token_hex(16))" > "$TOKEN_FILE"
TOKEN=$(cat "$TOKEN_FILE")
mkdir -p /tmp/spark-logs

if ! pgrep -f "jupyter-server.*--port=8888|jupyter_server.*--port=8888" > /dev/null; then
  cd "$ROOT"
  setsid nohup python -m jupyter_server --ServerApp.ip=127.0.0.1 --port=8888 --no-browser \
    --ServerApp.token="$TOKEN" --ServerApp.root_dir="$ROOT" --ServerApp.disable_check_xsrf=True \
    --ServerApp.allow_origin='*' > /tmp/spark-logs/jupyter.log 2>&1 < /dev/null &
fi

for _ in $(seq 30); do (echo > /dev/tcp/127.0.0.1/8888) 2>/dev/null && break; sleep 1; done
echo "Jupyter server up: $( (echo > /dev/tcp/127.0.0.1/8888) 2>/dev/null && echo yes || echo NO ) (log: /tmp/spark-logs/jupyter.log)"
