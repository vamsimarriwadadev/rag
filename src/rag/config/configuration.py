from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

BASE_DIR = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    upload_path: str = Field(default="./upload")
    qdrant_url: str = Field(default="http://localhost:6333")
    embedding_model: str = Field(default="sentence-transformers/all-MiniLM-L6-v2")
    groq_api_key: str = Field(default="")
    llm_model: str = Field(default="llama-3.3-70b-versatile")
    langfuse_public_key: str = Field(default="")
    langfuse_secret_key: str = Field(default="")
    langfuse_base_url: str = Field(default="https://cloud.langfuse.com")
    environment: str = Field(default="development")

    model_config = SettingsConfigDict(
        env_file=(BASE_DIR / ".env", ".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
config = settings