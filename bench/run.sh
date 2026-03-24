#!/bin/bash
set -euo pipefail

# Terminal-Bench 2.0 with your-taste enhanced Claude Code
# Usage:
#   ./bench/run.sh                    # default: sonnet 4.6, concurrency 8
#   ./bench/run.sh opus               # use opus 4.6
#   ./bench/run.sh sonnet 4            # sonnet with concurrency 4

MODEL_TIER="${1:-sonnet}"
CONCURRENCY="${2:-8}"

case "$MODEL_TIER" in
  sonnet)  MODEL="anthropic/claude-sonnet-4-6" ;;
  opus)    MODEL="anthropic/claude-opus-4-6" ;;
  haiku)   MODEL="anthropic/claude-haiku-4-5" ;;
  *)       MODEL="$MODEL_TIER" ;;  # allow direct model ID
esac

echo "=== Terminal-Bench 2.0 ==="
echo "Agent:       claude-code-with-taste"
echo "Model:       $MODEL"
echo "Concurrency: $CONCURRENCY"
echo "=========================="

cd "$(dirname "$0")/.."

harbor run \
  -d terminal-bench@2.0 \
  -m "$MODEL" \
  --agent-import-path bench.agent:ClaudeCodeWithTaste \
  -n "$CONCURRENCY"
