"""FastAPI entrypoint for the quantum simulation engine."""

from fastapi import FastAPI
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Process configuration loaded from the environment."""

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql://quantum:quantum@localhost:5432/quantum"
    redis_url: str = "redis://localhost:6379/0"


class HealthResponse(BaseModel):
    """Liveness payload returned by GET /health."""

    status: str


def create_app() -> FastAPI:
    """Build the engine application and validate configuration at startup."""
    settings = Settings()
    app = FastAPI(title="Quantum Learning Engine")
    app.state.settings = settings

    @app.get("/health", response_model=HealthResponse)
    async def health() -> HealthResponse:
        return HealthResponse(status="ok")

    return app


app = create_app()
