"""Application settings loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "MedChain AI-EHR"
    APP_ENV: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api"
    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_CORS_ORIGINS: List[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    JWT_SECRET_KEY: str = "CHANGE_ME_DEV_SECRET_KEY_AT_LEAST_32_CHARS_LONG"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    RATE_LIMIT_AUTH_PER_MINUTE: int = 15
    RATE_LIMIT_ANALYZE_PER_MINUTE: int = 20

    DATABASE_URL: str = (
        "postgresql+psycopg://medchain_user:medchain_dev_password@localhost:5432/medchain_ehr"
    )

    STORAGE_ROOT: str = str(ROOT_DIR / "storage")
    MAX_IMAGE_UPLOAD_BYTES: int = 10 * 1024 * 1024

    AI_DEVICE: str = "auto"
    AI_DEFAULT_MODEL: str = "efficientnet_b0"
    AI_ARTIFACTS_DIR: str = str(ROOT_DIR / "ai_engine" / "artifacts")
    AI_DATASET_DIR: str = str(ROOT_DIR / "ai_engine" / "datasets" / "data")

    BLOCKCHAIN_RPC_URL: str = "http://127.0.0.1:8545"
    BLOCKCHAIN_CHAIN_ID: int = 31337
    MEDICAL_RECORDS_CONTRACT_ADDRESS: str = ""
    BLOCKCHAIN_SIGNER_PRIVATE_KEY: str = (
        "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"
    )
    BLOCKCHAIN_DEFAULT_ORG_ID: str = "ORG-METRO-GENERAL-01"
    BLOCKCHAIN_DEPLOYMENT_FILE: str = str(ROOT_DIR / "blockchain" / "deployment.json")

    @property
    def storage_path(self) -> Path:
        p = Path(self.STORAGE_ROOT)
        return p if p.is_absolute() else (ROOT_DIR / p).resolve()

    @property
    def ai_artifacts_path(self) -> Path:
        p = Path(self.AI_ARTIFACTS_DIR)
        return p if p.is_absolute() else (ROOT_DIR / p).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()
