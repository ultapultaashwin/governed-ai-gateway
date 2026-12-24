#!/usr/bin/env bash
# One-time local setup. Nothing it creates is committed (see .gitignore).
set -euo pipefail
cd "$(dirname "$0")/.."

: "${KRAKEND_LICENSE_FILE:?Set KRAKEND_LICENSE_FILE to the path of your KrakenD Enterprise license (it stays outside this repo)}"
[ -f "$KRAKEND_LICENSE_FILE" ] || { echo "No license file at $KRAKEND_LICENSE_FILE" >&2; exit 1; }
case "$(cd "$(dirname "$KRAKEND_LICENSE_FILE")" && pwd)" in
  "$PWD"|"$PWD"/*) [[ "$KRAKEND_LICENSE_FILE" == *secrets/* ]] || { echo "Keep the license outside the repo or under secrets/ (git-ignored)" >&2; exit 1; } ;;
esac

echo "1/3 Local models (about 1.4 GB, once)"
mkdir -p models/ollama models/embeddings/all-MiniLM-L6-v2
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e OLLAMA_MODELS=/models \
  -v "$PWD/models/ollama:/models" --entrypoint sh ollama/ollama:0.40.4 \
  -c 'ollama serve >/dev/null 2>&1 & sleep 3 && ollama pull qwen2.5:0.5b && ollama pull qwen2.5:1.5b'

echo "2/3 Embedding model for the semantic cache (about 90 MB)"
M=models/embeddings/all-MiniLM-L6-v2
B=https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/main
[ -s "$M/model.onnx" ] || curl -fsSL -o "$M/model.onnx" "$B/onnx/model.onnx"
for f in tokenizer.json tokenizer_config.json config.json special_tokens_map.json vocab.txt; do
  [ -s "$M/$f" ] || curl -fsSL -o "$M/$f" "$B/$f"
done

echo "3/3 Identity provider keys and demo tokens"
scripts/mint.sh
echo "Setup complete. Next: make up && make test"
