#!/bin/sh
set -eu

PORT=8000
STRUCTURED=0
STRUCTURED_METADATA=0

usage() {
  cat <<'EOF'
Usage: conformance/run_mock.sh [--port PORT] [--structured] [--structured-metadata]

Options:
  --port PORT              Port for MockLSA (default: 8000)
  --structured             Enable structured:v0.1 module
  --structured-metadata    Publish structured metadata (requires --structured)
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    --port)
      if [ $# -lt 2 ]; then
        echo "Missing value for --port" >&2
        exit 2
      fi
      PORT="$2"
      shift 2
      ;;
    --structured)
      STRUCTURED=1
      shift
      ;;
    --structured-metadata)
      STRUCTURED_METADATA=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 2
      ;;
  esac
done

if [ "$STRUCTURED_METADATA" -eq 1 ] && [ "$STRUCTURED" -ne 1 ]; then
  echo "--structured-metadata requires --structured" >&2
  exit 2
fi

PYTHON_BIN="conformance/.venv/bin/python"
PYTEST_BIN="conformance/.venv/bin/pytest"

if [ ! -x "$PYTHON_BIN" ]; then
  PYTHON_BIN="python"
fi
if [ ! -x "$PYTEST_BIN" ]; then
  PYTEST_BIN="pytest"
fi

SERVER_ARGS="--host 127.0.0.1 --port ${PORT}"
if [ "$STRUCTURED" -eq 1 ]; then
  SERVER_ARGS="$SERVER_ARGS --structured"
fi
if [ "$STRUCTURED_METADATA" -eq 1 ]; then
  SERVER_ARGS="$SERVER_ARGS --structured-metadata"
fi

$PYTHON_BIN conformance/mock_server/server.py $SERVER_ARGS >/tmp/mock_lsa_server.log 2>&1 &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

sleep 0.5

PYTEST_ARGS="--endpoint http://127.0.0.1:${PORT}"
if [ "$STRUCTURED_METADATA" -eq 1 ]; then
  PYTEST_ARGS="$PYTEST_ARGS --expect-structured-metadata"
fi

$PYTEST_BIN -c conformance/pytest.ini conformance $PYTEST_ARGS
