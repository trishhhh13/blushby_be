import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import InterfaceError, OperationalError, SQLAlchemyError

from app.api.routes.auth import router as auth_router
from app.api.routes.chats import router as chats_router
from app.api.routes.health import router as health_router
from app.api.routes.letters import router as letters_router
from app.api.routes.matches import router as matches_router
from app.api.routes.ui import router as ui_router
from app.api.routes.users import router as users_router
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import get_engine
from app.models import chat as _chat_models  # noqa: F401
from app.models import letter as _letter_models  # noqa: F401
from app.models import user as _user_models  # noqa: F401

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    """Ensure database tables exist on startup when DATABASE_URL is configured."""
    engine = get_engine()
    if engine is not None:
        try:
            Base.metadata.create_all(bind=engine)
            alter_statements = [
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio VARCHAR(500)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS hobbies VARCHAR(64)[] NOT NULL DEFAULT '{}'",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS relationship_intent VARCHAR(120)",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS coins_balance INTEGER NOT NULL DEFAULT 120",
                "ALTER TABLE users ADD COLUMN IF NOT EXISTS hype_points INTEGER NOT NULL DEFAULT 0",
            ]
            for stmt in alter_statements:
                try:
                    with engine.begin() as conn:
                        conn.execute(text(stmt))
                except SQLAlchemyError as col_exc:
                    logger.warning("Column migration failed (%s): %s", stmt, col_exc)
        except SQLAlchemyError as exc:
            logger.warning("Could not initialize database tables on startup: %s", exc)
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(SQLAlchemyError)
    def handle_sqlalchemy_error(_: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("Database error: %s", exc)
        if isinstance(exc, (OperationalError, InterfaceError)):
            return JSONResponse(
                status_code=503,
                content={"detail": "Database unreachable"},
            )
        reason = str(getattr(exc, "orig", exc)).splitlines()[0]
        return JSONResponse(
            status_code=500,
            content={"detail": f"Database error ({type(exc).__name__}): {reason}"},
        )

    application.include_router(health_router)
    application.include_router(auth_router)
    application.include_router(users_router)
    application.include_router(letters_router)
    application.include_router(matches_router)
    application.include_router(chats_router)
    application.include_router(ui_router)

    @application.get("/", tags=["root"])
    def root() -> dict[str, str]:
        return {
            "service": settings.app_name,
            "version": settings.app_version,
            "environment": settings.environment,
        }

    return application


app = create_app()

