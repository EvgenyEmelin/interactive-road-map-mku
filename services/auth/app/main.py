from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from shared import db as shared_db
from shared.db import Base, dispose_engine, get_session, init_engine
from shared.middleware import RequestIdMiddleware
from shared.settings import BaseServiceSettings

from .api import router as auth_router
from .config import settings
from .models import UserRole
from .repository import UserRepository
from .security import hash_password


@asynccontextmanager
async def lifespan(app: FastAPI):
    base_settings = BaseServiceSettings()
    init_engine(base_settings)

    assert shared_db._engine is not None
    async with shared_db._engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    if settings.first_admin_email and settings.first_admin_password:
        async for db in get_session():
            repo = UserRepository(db)
            existing = await repo.get_by_email(settings.first_admin_email)
            if existing is None:
                await repo.create(
                    email=settings.first_admin_email,
                    full_name="System Administrator",
                    hashed_password=hash_password(settings.first_admin_password),
                    role=UserRole.ADMIN,
                )
            break

    try:
        yield
    finally:
        await dispose_engine()


def create_app() -> FastAPI:
    base_settings = BaseServiceSettings()
    app = FastAPI(title="Road Atlas · Auth", version="0.1.0", lifespan=lifespan)
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=base_settings.cors_origins_list,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(auth_router)

    @app.get("/health", tags=["health"])
    async def health() -> dict:
        return {"status": "ok", "service": "auth"}

    return app


app = create_app()
