import os


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


# The flag is injected at runtime (compose -> .env). Fail closed: no
# placeholder default, a missing FLAG must be a visible misconfiguration.
FLAG = os.environ.get("FLAG", "")
if not FLAG:
    raise RuntimeError("FLAG environment variable is not set (see .env.example)")

OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:3b")
EMBED_MODEL = os.environ.get("OLLAMA_EMBED_MODEL", "nomic-embed-text")
TEMPERATURE = float(os.environ.get("OLLAMA_TEMPERATURE", "0.1"))

# --- Anti-abuse / cost controls (all overridable by env) ---
LLM_TIMEOUT = _int("LLM_TIMEOUT", 90)            # s, per Ollama call
LLM_MAX_TOKENS = _int("LLM_MAX_TOKENS", 512)     # num_predict (output cap)
LLM_MAX_CONCURRENCY = _int("LLM_MAX_CONCURRENCY", 4)  # in-flight LLM calls per app
LLM_QUEUE_WAIT = _int("LLM_QUEUE_WAIT", 20)      # s to wait for a free slot
AGENT_DEADLINE = _int("AGENT_DEADLINE", 170)     # s, whole agent loop
RATE_LIMIT = _int("RATE_LIMIT", 20)              # POST /api/* per IP per window
RATE_WINDOW = _int("RATE_WINDOW", 60)
MAX_INFLIGHT_PER_IP = _int("MAX_INFLIGHT_PER_IP", 2)
MAX_BODY_BYTES = _int("MAX_BODY_BYTES", 16384)
