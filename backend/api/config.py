from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Intel Log Analyzer"
    app_version: str = "1.0.0"
    environment: str = "development"
    frontend_url: str = "http://localhost:5174"

    anthropic_api_key: str = ""

    secret_key: str = "change-this-in-production-minimum-32-characters"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    chroma_persist_dir: str = "./data/chroma"
    embedding_model: str = "all-MiniLM-L6-v2"

    @property
    def llm_mock_mode(self) -> bool:
        return not self.anthropic_api_key

    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"


@lru_cache()
def get_settings() -> Settings:
    return Settings()