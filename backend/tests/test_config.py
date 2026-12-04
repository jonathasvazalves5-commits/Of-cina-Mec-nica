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
