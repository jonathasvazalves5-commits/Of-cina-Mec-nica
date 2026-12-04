import pytest

from app.config import Settings


@pytest.mark.parametrize(
    ("database_url", "expected_url"),
    [
        (
            "postgres://user:pass@db.example/oficina",
            "postgresql+psycopg://user:pass@db.example/oficina",
        ),
        (
            "postgresql://user:pass@db.example/oficina",
            "postgresql+psycopg://user:pass@db.example/oficina",
        ),
        (
            "postgresql+psycopg://user:pass@db.example/oficina",
            "postgresql+psycopg://user:pass@db.example/oficina",
        ),
    ],
)
def test_database_url_uses_psycopg_driver(database_url: str, expected_url: str) -> None:
    settings = Settings(
        database_url=database_url,
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
    )

    assert settings.database_url == expected_url


def test_application_url_must_point_to_its_root() -> None:
    settings = Settings(
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        url_aplicacao="https://oficina.example.com/",
    )

    assert settings.url_aplicacao == "https://oficina.example.com"
    with pytest.raises(ValueError):
        Settings(
            jwt_secret="test-secret-that-is-at-least-32-bytes-long",
            url_aplicacao="https://oficina.example.com/app",
        )


def test_brevo_api_key_uses_render_environment_variable(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "test-secret-that-is-at-least-32-bytes-long")
    monkeypatch.setenv("BREVO_API_KEY", "chave-de-teste")

    settings = Settings()

    assert settings.chave_api_brevo is not None
    assert settings.chave_api_brevo.get_secret_value() == "chave-de-teste"
