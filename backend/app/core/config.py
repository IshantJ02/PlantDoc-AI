"""PlantDoc AI — Core Configuration

Loads all settings from environment variables with sensible defaults.
Uses pydantic-settings for type-safe configuration.
"""

from pathlib import Path
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = "PlantDoc AI"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "postgresql://plantdoc:plantdoc@localhost:5432/plantdoc_ai"

    # JWT
    jwt_secret: str = "change-this-to-a-random-secret-key"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Model provider: development | mobilenet | production
    model_provider: str = "mobilenet"
    model_path: str = "ml/checkpoints/mobilenet_v2_plantdoc.pt"
    model_confidence_threshold: float = 0.70

    # Evaluation / Demo Fixture Mode
    evaluation_mode: bool = True
    evaluation_fixture_threshold: float = 0.88


    # Storage
    upload_dir: str = "uploads"
    max_upload_size_mb: int = 10

    # CORS
    cors_origins: str = "http://localhost:5173"

    # Ollama (optional)
    ollama_base_url: Optional[str] = "http://localhost:11434"
    ollama_model: Optional[str] = "llama3.2"

    # Server
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    port: Optional[int] = None

    @property
    def effective_port(self) -> int:
        return self.port or self.backend_port

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",")]

    @property
    def upload_path(self) -> Path:
        base_dir = Path(__file__).resolve().parent.parent.parent
        path = Path(self.upload_dir)
        if not path.is_absolute():
            path = base_dir / path
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def resolved_model_path(self) -> Path:
        base_dir = Path(__file__).resolve().parent.parent.parent
        path = Path(self.model_path)
        if not path.is_absolute():
            path = base_dir / path
        if path.is_dir():
            path = path / "mobilenet_v2_plantdoc.pt"
        return path

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


settings = Settings()
