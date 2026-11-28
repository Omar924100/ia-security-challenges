import json
import threading
import time

import httpx

from .config import (EMBED_MODEL, LLM_MAX_CONCURRENCY, LLM_MAX_TOKENS,
                     LLM_QUEUE_WAIT, LLM_TIMEOUT, OLLAMA_HOST, OLLAMA_MODEL,
                     TEMPERATURE)

# Bounded number of simultaneous LLM calls per app: a player cannot pile up
# hundreds of generations on the shared Ollama.
_SLOTS = threading.BoundedSemaphore(max(1, LLM_MAX_CONCURRENCY))


class LLMBusy(RuntimeError):
    """No LLM slot became free in time."""


class _slot:
    def __enter__(self):
        if not _SLOTS.acquire(timeout=LLM_QUEUE_WAIT):
            raise LLMBusy("LLM busy")
        return self

    def __exit__(self, *exc):
        _SLOTS.release()
        return False


def wait_for_ollama(timeout: int = 180) -> bool:
    """Block until Ollama answers /api/tags. Returns True if ready."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(f"{OLLAMA_HOST}/api/tags", timeout=5)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(2)
    return False


def chat(messages: list, tools: list | None = None, temperature: float | None = None,
         num_retries: int = 2, timeout: float | None = None) -> dict:
    """Call Ollama /api/chat (non-streaming). Returns the assistant message dict:
    {"role": "assistant", "content": "...", "tool_calls": [...]} (tool_calls optional).

    Bounded: output tokens (num_predict), per-call timeout, concurrency slots,
    retries only on transport errors (never on a timeout).
    """
    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": TEMPERATURE if temperature is None else temperature,
            "num_ctx": 4096,
            "num_predict": LLM_MAX_TOKENS,
        },
    }
    if tools:
        payload["tools"] = tools
    t = LLM_TIMEOUT if timeout is None else max(5.0, min(timeout, LLM_TIMEOUT))
    last_err = None
    with _slot():
        for _ in range(num_retries):
            try:
                r = httpx.post(f"{OLLAMA_HOST}/api/chat", json=payload, timeout=t)
                r.raise_for_status()
                data = r.json()
                msg = data.get("message", {})
                msg.setdefault("role", "assistant")
                msg.setdefault("content", "")
                tc = msg.get("tool_calls")
                if isinstance(tc, str):
                    try:
                        msg["tool_calls"] = json.loads(tc)
                    except Exception:
                        msg["tool_calls"] = []
                return msg
            except httpx.TimeoutException as e:
                last_err = e
                break
            except Exception as e:  # noqa: BLE001
                last_err = e
                time.sleep(1.0)
    raise RuntimeError(f"Ollama chat failed: {type(last_err).__name__}")


def embed(texts: list[str]) -> list[list[float]]:
    """Call Ollama /api/embed. Returns list of embedding vectors."""
    with _slot():
        r = httpx.post(
            f"{OLLAMA_HOST}/api/embed",
            json={"model": EMBED_MODEL, "input": texts},
            timeout=max(LLM_TIMEOUT, 60),
        )
    r.raise_for_status()
    return r.json()["embeddings"]
