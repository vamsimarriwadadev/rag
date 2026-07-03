from email.policy import default
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    upload_path: str = Field(default="./upload")
    qdrant_url: str = Field(default="http://localhost:6333")
    embedding_model: str
    groq_api_key: str
    llm_model: str

    model_config = SettingsConfigDict(
        env_file="./../.env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
config = settings