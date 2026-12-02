from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared.db import dispose_engine, init_engine
from shared.middleware import RequestIdMiddleware
from shared.settings import BaseServiceSettings

from .api import router as roads_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_engine(BaseServiceSettings())
    try:
        yield
    finally:
        await dispose_engine()


def create_app() -> FastAPI:
    settings = BaseServiceSettings()
    app = FastAPI(title="Road Atlas · Roads", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(roads_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", "service": "roads"}

    return app


app = create_app()
