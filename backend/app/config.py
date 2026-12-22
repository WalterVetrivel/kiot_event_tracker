"""Settings, read from the .env file in the project folder."""

from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=PROJECT_DIR / ".env", extra="ignore")

    demo_login: bool = True
    host: str = "localhost"
    data_dir: Path = Path("data")
    port: int = Field(default=8000, ge=1, le=65535)
    groq_api_key: SecretStr = SecretStr("")
    groq_model: str = "openai/gpt-oss-120b"
    ollama_url: str = "http://localhost:11434"
    tesseract_path: str = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

    @field_validator("data_dir")
    @classmethod
    def inside_project(cls, value: Path) -> Path:
        """Relative paths start at the project folder, wherever the app is run from."""
        return (PROJECT_DIR / value).resolve()

    @model_validator(mode="after")
    def keep_demo_on_this_laptop(self) -> Self:
        if self.demo_login and self.host not in ("localhost", "127.0.0.1"):
            raise ValueError(
                "DEMO_LOGIN lets anyone sign in as anyone, so it works only with HOST=localhost."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
