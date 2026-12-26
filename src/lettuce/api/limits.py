"""Turns away what should not reach the reader, before anything is written to disk."""

from typing import Final

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

LARGEST: Final = 16 * 1024 * 1024


def _reason(headers: dict[bytes, bytes]) -> tuple[int, str] | None:
    size = headers.get(b"content-length", b"")
    if headers.get(b"sec-fetch-site") == b"cross-site":
        return 403, "only the page of the reader can send photos"
    if not size.isdigit():
        return 411, "say how large the photo is"
    if int(size) > LARGEST:
        return 413, "the photo is larger than 15 MB"
    return None


class Door:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in {"POST", "PATCH"}:
            reason = _reason(dict(scope["headers"]))
            if reason:
                status, detail = reason
                await JSONResponse({"detail": detail}, status)(scope, receive, send)
                return
        await self.app(scope, receive, send)
