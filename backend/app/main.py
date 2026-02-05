from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .core.config import settings
from .core.db import init_db
from .routes.health import router as health_router
from .routes.series import router as series_router


def create_app() -> FastAPI:
    app = FastAPI(title="forecast-api")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health_router, prefix=settings.api_prefix)
    app.include_router(series_router, prefix=settings.api_prefix)

    @app.on_event("startup")
    def _startup() -> None:
        init_db()

    return app


app = create_app()
