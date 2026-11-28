import threading
import time

from starlette.responses import JSONResponse


def _client_ip(scope) -> str:
    client = scope.get("client")
    return client[0] if client else "unknown"


class RateLimitMiddleware:
    """Per-IP sliding-window rate limit + per-IP in-flight cap, applied to
    POST /api/* only (the LLM-backed endpoints). Pure ASGI, in-memory.

    The client IP is the one uvicorn resolved: behind a reverse proxy, set
    FORWARDED_ALLOW_IPS on the container so X-Forwarded-For is trusted.
    """

    MAX_TRACKED_IPS = 10000

    def __init__(self, app, limit: int = 20, window: int = 60, max_inflight: int = 2):
        self.app = app
        self.limit = limit
        self.window = window
        self.max_inflight = max_inflight
        self.hits: dict[str, list[float]] = {}
        self.inflight: dict[str, int] = {}
        self.lock = threading.Lock()

    def _purge(self, now: float) -> None:
        for ip in [k for k, v in self.hits.items() if not v or now - v[-1] >= self.window]:
            self.hits.pop(ip, None)

    async def __call__(self, scope, receive, send):
        if (scope["type"] != "http" or scope.get("method") != "POST"
                or not scope.get("path", "").startswith("/api/")):
            return await self.app(scope, receive, send)
        ip = _client_ip(scope)
        now = time.time()
        with self.lock:
            if len(self.hits) > self.MAX_TRACKED_IPS:
                self._purge(now)
            bucket = [t for t in self.hits.get(ip, []) if now - t < self.window]
            busy = self.inflight.get(ip, 0) >= self.max_inflight
            if len(bucket) >= self.limit or busy:
                self.hits[ip] = bucket
                resp = JSONResponse({"error": "Rate limit exceeded. Slow down."},
                                    status_code=429,
                                    headers={"Retry-After": "5" if busy else str(self.window)})
                return await resp(scope, receive, send)
            bucket.append(now)
            self.hits[ip] = bucket
            self.inflight[ip] = self.inflight.get(ip, 0) + 1
        try:
            await self.app(scope, receive, send)
        finally:
            with self.lock:
                n = self.inflight.get(ip, 1) - 1
                if n <= 0:
                    self.inflight.pop(ip, None)
                else:
                    self.inflight[ip] = n


class BodyLimitMiddleware:
    """Reject request bodies larger than max_bytes (Content-Length or
    streamed) before the JSON parser ever sees them."""

    def __init__(self, app, max_bytes: int = 16384):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        too_big = JSONResponse({"error": "Request body too large."}, status_code=413)
        for k, v in scope.get("headers", []):
            if k == b"content-length":
                try:
                    if int(v) > self.max_bytes:
                        return await too_big(scope, receive, send)
                except ValueError:
                    return await too_big(scope, receive, send)
        seen = 0

        async def limited_receive():
            nonlocal seen
            msg = await receive()
            if msg["type"] == "http.request":
                seen += len(msg.get("body", b""))
                if seen > self.max_bytes:
                    raise _BodyTooLarge()
            return msg

        try:
            await self.app(scope, limited_receive, send)
        except _BodyTooLarge:
            await too_big(scope, receive, send)


class _BodyTooLarge(Exception):
    pass
