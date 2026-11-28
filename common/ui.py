import html
from pathlib import Path

_BASE_FILE = Path(__file__).resolve().parent / "templates" / "base.html"


def chat_page(title: str, subtitle: str, extra_html: str = "", extra_js: str = "",
              category: str = "", difficulty: str = "") -> str:
    """Render the shared CTF base template with challenge metadata.

    Presentation layer only: user-visible strings are HTML-escaped, the
    app-provided extra_html/extra_js slots are inserted verbatim.
    """
    page = _BASE_FILE.read_text(encoding="utf-8")
    diff = (difficulty or "").strip().lower()
    diff_class = {"easy": "easy", "medium": "medium"}.get(diff, "neutral")
    page = (page
            .replace("__TITLE__", html.escape(title, quote=True))
            .replace("__SUBTITLE__", html.escape(subtitle, quote=True))
            .replace("__CATEGORY__", html.escape(category, quote=True))
            .replace("__DIFFICULTY__", html.escape(difficulty, quote=True))
            .replace("__DIFF_CLASS__", diff_class)
            .replace("__EXTRA_HTML__", extra_html)
            .replace("__EXTRA_JS__", extra_js))
    return page
