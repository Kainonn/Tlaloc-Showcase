"""FastAPI application entrypoint for Tlaloc."""

from fastapi import FastAPI

from api.middleware.logging import log_request
from api.routes.analyze import router as analyze_router
from api.routes.chat import router as chat_router
from api.routes.health import router as health_router
from config.settings import get_settings


APP_DESCRIPTION = "Independent core intelligence service for Endex."


def register_middlewares(app: FastAPI) -> None:
    """Register API middleware stack."""
    app.middleware("http")(log_request)


def register_routers(app: FastAPI) -> None:
    """Register API routers.

    Keep this function as the single place to include new routers as the
    service grows.
    """
    app.include_router(health_router)
    app.include_router(chat_router)
    app.include_router(analyze_router)


def create_app() -> FastAPI:
    """Assemble and return the FastAPI app instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=APP_DESCRIPTION,
        debug=settings.debug,
    )

    register_middlewares(app)
    register_routers(app)

    return app


app = create_app()
