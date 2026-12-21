#!/bin/sh
# Start Ollama with WSL2 GPU passthrough.
# Requires WSL2 with the NVIDIA driver exposing /dev/dxg and /usr/lib/wsl/lib.
set -e

docker rm -f ollama >/dev/null 2>&1 || true
docker run -d --name ollama --restart unless-stopped \
  --device /dev/dxg \
  -v /usr/lib/wsl:/usr/lib/wsl:ro \
  -v ollama:/root/.ollama \
  -e LD_LIBRARY_PATH=/usr/lib/wsl/lib \
  -e NVIDIA_VISIBLE_DEVICES=all \
  -e NVIDIA_DRIVER_CAPABILITIES=compute,utility \
  -e OLLAMA_HOST=0.0.0.0:11434 \
  -p 11434:11434 \
  ollama/ollama:latest

echo "ollama started with WSL2 GPU; check with: ollama ps"
