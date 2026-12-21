from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    APP_NAME: str = "Import-Export Service"

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    API_KEY: str = Field(min_length=16)

    MAX_FILE_SIZE_MB: int = 10

    LOG_LEVEL: str = "INFO"
    LOG_FILE: str = "logs/app.log"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
