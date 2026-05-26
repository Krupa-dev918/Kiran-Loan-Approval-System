#!/usr/bin/env bash
# Launch the FastAPI microservice and Streamlit UI.
set -e
cd "$(dirname "$0")"
export PYTHONPATH="$(pwd)"
[ -f .env ] && set -a && source .env && set +a

# Use the project venv if it exists.
if [ -d ".venv" ]; then
  source .venv/bin/activate
fi

uvicorn api.main:app --host "${API_HOST:-0.0.0.0}" --port "${API_PORT:-8000}" &
API_PID=$!
trap "kill $API_PID 2>/dev/null || true" EXIT

sleep 2
streamlit run ui/streamlit_app.py --server.address 0.0.0.0 --server.port 8501
