#!/bin/sh
# Pulls the two Ollama models used by every challenge.
# Usage: OLLAMA_HOST=http://<ollama-host>:11434 ./init-models.sh
set -e

OLLAMA_HOST="${OLLAMA_HOST:-http://localhost:11434}"
CHAT_MODEL="${OLLAMA_MODEL:-llama3.2:3b}"
EMBED_MODEL="${OLLAMA_EMBED_MODEL:-nomic-embed-text}"

echo "[*] Waiting for Ollama at ${OLLAMA_HOST}..."
until curl -sf "${OLLAMA_HOST}/api/tags" > /dev/null 2>&1; do
  sleep 2
done

echo "[*] Pulling chat model: ${CHAT_MODEL}"
ollama pull "${CHAT_MODEL}" 2>/dev/null || curl -s -X POST "${OLLAMA_HOST}/api/pull" -d "{\"name\": \"${CHAT_MODEL}\"}"

echo "[*] Pulling embedding model: ${EMBED_MODEL}"
ollama pull "${EMBED_MODEL}" 2>/dev/null || curl -s -X POST "${OLLAMA_HOST}/api/pull" -d "{\"name\": \"${EMBED_MODEL}\"}"

echo "[+] Models ready."
