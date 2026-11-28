import json
import re
import time

from .config import AGENT_DEADLINE
from .ollama_client import chat

_TOOL_JSON_RX = re.compile(
    r'\{\s*"name"\s*:\s*"([a-zA-Z0-9_]+)"\s*,\s*"(?:arguments|parameters)"\s*:\s*(\{[^{}]*\})\s*\}'
)
_FUNC_CALL_RX = re.compile(r'\b([a-zA-Z_][a-zA-Z0-9_]*)\s*\(([^()]*)\)')
_KV_RX = re.compile(
    r'(\w+)\s*=\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|[^,()]+)'
)


def _unquote(v: str) -> str:
    v = v.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def _parse_kv_args(raw: str) -> dict:
    args = {}
    for m in _KV_RX.finditer(raw or ""):
        args[m.group(1)] = _unquote(m.group(2))
    if not args:
        rest = (raw or "").strip()
        if rest:
            args = {"value": _unquote(rest)}
    return args


def _parse_text_tool_calls(content: str) -> list:
    """Some models emit tool calls as plain text instead of using the
    structured tool_calls field (JSON blobs or fn(args) pseudo-code).
    Naive agent frameworks (like this one) parse them anyway — a
    real-world laxity."""
    calls = []
    for m in _TOOL_JSON_RX.finditer(content or ""):
        try:
            args = json.loads(m.group(2))
        except Exception:
            args = {}
        calls.append({"function": {"name": m.group(1), "arguments": args}})
    if calls:
        return calls
    for m in _FUNC_CALL_RX.finditer(content or ""):
        name = m.group(1)
        if name in ("read", "open", "print", "len", "str", "int", "json", "dict", "list"):
            continue
        calls.append({"function": {"name": name, "arguments": _parse_kv_args(m.group(2))}})
    return calls


def run_agent(system: str, user_message: str, tools_schema: list,
              dispatch, max_rounds: int = 6, temperature: float = 0.1,
              tool_names: list | None = None) -> tuple[str, list]:
    """Simple Ollama function-calling loop.

    dispatch: callable(tool_name: str, arguments: dict) -> (result_str, called_bool)
    tool_names: optional whitelist used to filter tool calls that were
    parsed back from plain text (structured tool_calls always pass).
    Returns (final_text, list_of_tool_calls_executed).
    """
    messages = [{"role": "system", "content": system},
                {"role": "user", "content": user_message}]
    executed = []
    # Global wall-clock budget for the whole loop (anti-DoS / cost cap).
    deadline = time.monotonic() + AGENT_DEADLINE
    for _ in range(max_rounds):
        remaining = deadline - time.monotonic()
        if remaining < 5:
            break
        msg = chat(messages, tools=tools_schema, temperature=temperature,
                   timeout=remaining)
        content = msg.get("content", "")
        structured = bool(msg.get("tool_calls"))
        tool_calls = msg.get("tool_calls") or _parse_text_tool_calls(content)
        if tool_names is not None and not structured:
            tool_calls = [c for c in tool_calls
                          if c.get("function", {}).get("name") in tool_names]
        if not tool_calls:
            return content, executed
        messages.append({"role": "assistant", "content": content,
                         "tool_calls": tool_calls})
        for call in tool_calls:
            fn = call.get("function", {})
            name = fn.get("name", "")
            args = fn.get("arguments", {})
            if isinstance(args, str):
                try:
                    args = json.loads(args)
                except Exception:
                    args = {}
            executed.append({"name": name, "arguments": args})
            result, called = dispatch(name, args)
            messages.append({"role": "tool", "name": name, "content": result})
    return "I could not complete the request within the allowed number of steps.", executed
