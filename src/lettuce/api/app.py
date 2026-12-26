"""Puts the endpoints, the page and the history together."""

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Final

from fastapi import FastAPI
from sqlalchemy import Engine
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

from lettuce.api import history, readings
from lettuce.api.limits import Door
from lettuce.api.storage import open_database
from lettuce.model import HERE, Reader, reader

THIS_COMPUTER: Final = ["localhost", "127.0.0.1"]
PAGE: Final = Path(__file__).parents[3] / "frontend" / "dist"


class Page(StaticFiles):
    """The page handles its own addresses: any that is not a file opens it."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except HTTPException:
            if Path(path).suffix:
                raise
            return await super().get_response("index.html", scope)


def create_api(engine: Engine, pods: Reader) -> FastAPI:
    api = FastAPI(title="Lettuce stage reader", version="1.0.0")
    api.state.engine = engine
    api.state.reader = pods
    api.include_router(readings.router)
    api.include_router(history.router)

    @api.get("/metrics")
    def metrics() -> dict[str, object]:
        """How often the network is right, measured on machines it had not seen."""
        measures: dict[str, object] = json.loads((HERE / "metrics.json").read_text("utf-8"))
        return measures

    @api.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return api


def create_site(
    database: str | None = None, pods: Reader | None = None, page: Path = PAGE
) -> FastAPI:
    """The API under /api and, when it has been built, the page under /."""
    engine = open_database(database)

    @asynccontextmanager
    async def until_it_stops(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    site = FastAPI(openapi_url=None, lifespan=until_it_stops)
    site.add_middleware(Door)
    site.add_middleware(TrustedHostMiddleware, allowed_hosts=THIS_COMPUTER)
    site.mount("/api", create_api(engine, pods or reader()))
    if (page / "index.html").exists():
        site.mount("/", Page(directory=page, html=True))
    return site
