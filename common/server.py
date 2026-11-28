from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse

from .config import MAX_BODY_BYTES, MAX_INFLIGHT_PER_IP, RATE_LIMIT, RATE_WINDOW
from .ratelimit import BodyLimitMiddleware, RateLimitMiddleware
from .ui import chat_page

_STATIC_DIR = Path(__file__).resolve().parent / "static"

_SEC_HEADERS = [
    (b"x-content-type-options", b"nosniff"),
    (b"x-frame-options", b"DENY"),
    (b"referrer-policy", b"no-referrer"),
]


class _SecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)

        async def _send(msg):
            if msg["type"] == "http.response.start":
                msg.setdefault("headers", [])
                msg["headers"] = list(msg["headers"]) + _SEC_HEADERS
            await send(msg)

        await self.app(scope, receive, _send)


def build_app(title: str, subtitle: str, extra_html: str = "", extra_js: str = "",
              category: str = "", difficulty: str = "",
              rate_limit: tuple | None = None) -> FastAPI:
    """Base FastAPI app with the chat UI at /, shared static assets under
    /static, a /health endpoint, body-size cap, rate limiting and security
    headers. No /docs, /redoc or /openapi.json.

    Challenges then register their own POST /api/chat. LLM-backed
    endpoints MUST be plain `def` (run in the threadpool): the Ollama client
    is synchronous and would otherwise freeze the event loop.
    """
    app = FastAPI(title=title, docs_url=None, redoc_url=None, openapi_url=None)
    page = chat_page(title, subtitle, extra_html, extra_js, category, difficulty)
    limit, window = rate_limit or (RATE_LIMIT, RATE_WINDOW)

    @app.get("/", response_class=HTMLResponse)
    async def index():
        return page

    @app.get("/static/ctf.css")
    async def ctf_css():
        return FileResponse(_STATIC_DIR / "ctf.css", media_type="text/css")

    @app.get("/static/chat.js")
    async def chat_js():
        return FileResponse(_STATIC_DIR / "chat.js",
                            media_type="application/javascript")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    # Order: last added = outermost. Headers -> body cap -> rate limit -> app.
    app.add_middleware(RateLimitMiddleware, limit=limit, window=window,
                       max_inflight=MAX_INFLIGHT_PER_IP)
    app.add_middleware(BodyLimitMiddleware, max_bytes=MAX_BODY_BYTES)
    app.add_middleware(_SecurityHeaders)
    return app
