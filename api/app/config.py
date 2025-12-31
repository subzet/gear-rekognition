"""
Application configuration using Pydantic Settings.
All settings are loaded from environment variables or .env file.
"""

import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from functools import lru_cache
from typing import List, Optional
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        # Use ENV_FILE from environment if set, otherwise default to .env
        env_file=os.getenv("ENV_FILE", ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    # Application
    APP_NAME: str = "Gear Rekognition API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # API
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database (Turso DB)
    # For local: file:./data/local.db
    # For remote: libsql://your-db.turso.io
    TURSO_DATABASE_URL: str
    TURSO_AUTH_TOKEN: str = ""
    # Set to True to use Turso Embedded Replicas (local cache)
    USE_DB_REPLICA: bool = False
    DB_REPLICA_PATH: str = "data/replica.db"

    # Redis (Upstash)
    UPSTASH_REDIS_URL: str
    UPSTASH_REDIS_TOKEN: str = ""  # Some clients include token in URL

    # Backblaze B2 Storage
    B2_KEY_ID: str
    B2_APPLICATION_KEY: str
    B2_BUCKET_NAME: str
    B2_ENDPOINT: str = "s3.us-west-002.backblazeb2.com"

    # Stripe
    STRIPE_SECRET_KEY: str
    STRIPE_PUBLISHABLE_KEY: str
    STRIPE_WEBHOOK_SECRET: str
    STRIPE_PHOTO_PROCESSING_PRICE_ID: str
    STRIPE_SEARCH_PRICE_ID: str

    # JWT Authentication
    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    REFRESH_TOKEN_EXPIRE_DAYS: int = 30

    # GitHub OAuth
    GITHUB_CLIENT_ID: Optional[str] = None
    GITHUB_CLIENT_SECRET: Optional[str] = None
    GITHUB_REDIRECT_URI: str = "http://localhost:8000/api/v1/auth/github/callback"

    # ML Models
    MODELS_DIR: str = str(Path(__file__).parent.parent.parent / "models")
    YOLO_MODEL_PATH: str = "yolov8n.pt"
    FASHION_MODEL_PATH: str = "deepfashion2_yolov8s-seg.pt"
    CLIP_MODEL_NAME: str = "openai/clip-vit-base-patch32"

    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60

    # File Upload Limits
    MAX_IMAGE_SIZE_MB: int = 50
    MAX_IMAGES_PER_UPLOAD: int = 200

    # CORS
    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"

    # Logging
    LOG_LEVEL: str = "INFO"

    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]

    @property
    def database_url(self) -> str:
        """
        Returns the base database URL.
        Note: The actual engine creation happens in session.py using connect_args.
        """
        return self.TURSO_DATABASE_URL

    @property
    def yolo_model_path(self) -> str:
        """Get absolute path to YOLO model."""
        return str(Path(self.MODELS_DIR) / self.YOLO_MODEL_PATH)

    @property
    def fashion_model_path(self) -> str:
        """Get absolute path to Fashion model."""
        return str(Path(self.MODELS_DIR) / self.FASHION_MODEL_PATH)

    @property
    def max_image_size_bytes(self) -> int:
        """Convert MB to bytes."""
        return self.MAX_IMAGE_SIZE_MB * 1024 * 1024


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to ensure settings are only loaded once.
    """
    return Settings()


# Global settings instance
settings = get_settings()
