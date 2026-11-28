"""Per-player session id (cookie) used to isolate player-generated state
(uploaded KB docs, posted reports) so one player's solve never leaks the
flag to another player. Not an auth mechanism."""
import re
import secrets

from fastapi import Request, Response

COOKIE = "ctf_sid"
_SID_RX = re.compile(r"^[A-Za-z0-9_-]{22,64}$")


def session_id(request: Request, response: Response) -> str:
    sid = request.cookies.get(COOKIE, "")
    if not _SID_RX.match(sid):
        sid = secrets.token_urlsafe(24)
    # Refresh on every call (sliding 12 h).
    response.set_cookie(COOKIE, sid, max_age=12 * 3600, httponly=True,
                        samesite="lax", path="/")
    return sid
