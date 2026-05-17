"""FastAPI application entrypoint."""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import get_settings, validate_settings_on_startup
from middleware.auth_middleware import AuthMiddleware
from middleware.rate_limit import RateLimitMiddleware
from routers import analytics, auth, branches, chat, colleges, predict, saved


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Startup/shutdown hooks: validate configuration before serving traffic."""
    validate_settings_on_startup()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    application.add_middleware(AuthMiddleware)
    # Outermost middleware executes first — throttle before JWT parsing work.
    application.add_middleware(RateLimitMiddleware, max_requests=300, window_seconds=60)

    application.include_router(colleges.router, prefix="/api/colleges", tags=["colleges"])
    application.include_router(branches.router, prefix="/api/branches", tags=["branches"])
    application.include_router(predict.router, prefix="/api/predict", tags=["predict"])
    application.include_router(chat.router, prefix="/api/chat", tags=["chat"])
    application.include_router(auth.router, prefix="/api/auth", tags=["auth"])
    application.include_router(analytics.router, prefix="/api/analytics", tags=["analytics"])
    application.include_router(saved.router, prefix="/api/saved", tags=["saved"])

    @application.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

    return application


app = create_app()
