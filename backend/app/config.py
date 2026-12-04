from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import AliasChoices, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/oficina"
    cors_origins: str = "http://localhost:5173"
    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = Field(default=30, gt=0)
    chave_api_brevo: SecretStr | None = Field(
        default=None,
        validation_alias=AliasChoices("BREVO_API_KEY", "chave_api_brevo"),
    )
    email_remetente: str | None = None
    url_aplicacao: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        if value.startswith("postgres://"):
            value = f"postgresql://{value.removeprefix('postgres://')}"
        if value.startswith("postgresql://"):
            return f"postgresql+psycopg://{value.removeprefix('postgresql://')}"
        return value

    @field_validator("url_aplicacao")
    @classmethod
    def validar_url_aplicacao(cls, value: str) -> str:
        normalized = value.rstrip("/")
        endereco = urlsplit(normalized)
        if (
            endereco.scheme not in {"http", "https"}
            or not endereco.netloc
            or endereco.path not in {"", "/"}
            or endereco.query
            or endereco.fragment
        ):
            raise ValueError("Informe a URL raiz da aplicação usando http:// ou https://.")
        return normalized

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
