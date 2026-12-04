from urllib.parse import parse_qs, urlsplit

from fastapi.testclient import TestClient

from app.config import Settings
from app.routers import auth as rota_autenticacao


def configuracoes_email() -> Settings:
    return Settings(
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        chave_api_brevo="chave-de-teste",
        email_remetente="oficina@example.com",
        url_aplicacao="https://oficina.example.com",
    )


def test_solicitacao_e_redefinicao_de_senha(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(rota_autenticacao, "get_settings", configuracoes_email)
    emails_enviados: list[tuple[str, str]] = []
    monkeypatch.setattr(
        rota_autenticacao,
        "enviar_email_redefinicao",
        lambda destinatario, link, configuracoes: emails_enviados.append((destinatario, link)),
    )
    cadastro = client.post(
        "/api/v1/auth/register",
        json={"email": "oficina@example.com", "password": "senha-antiga-segura-123"},
    )
    assert cadastro.status_code == 201

    solicitacao = client.post(
        "/api/v1/auth/solicitar-redefinicao-senha",
        json={"email": "OFICINA@example.com"},
    )
    assert solicitacao.status_code == 202
    assert len(emails_enviados) == 1
    assert emails_enviados[0][0] == "oficina@example.com"
    token = parse_qs(urlsplit(emails_enviados[0][1]).query)["token"][0]

    repetida = client.post(
        "/api/v1/auth/solicitar-redefinicao-senha",
        json={"email": "oficina@example.com"},
    )
    desconhecida = client.post(
        "/api/v1/auth/solicitar-redefinicao-senha",
        json={"email": "nao-existe@example.com"},
    )
    assert repetida.status_code == desconhecida.status_code == 202
    assert repetida.json() == desconhecida.json() == solicitacao.json()
    assert len(emails_enviados) == 1

    redefinicao = client.post(
        "/api/v1/auth/redefinir-senha",
        json={"token": token, "nova_senha": "senha-nova-segura-456"},
    )
    assert redefinicao.status_code == 200
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "oficina@example.com", "password": "senha-antiga-segura-123"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "oficina@example.com", "password": "senha-nova-segura-456"},
    ).status_code == 200
    assert client.post(
        "/api/v1/auth/redefinir-senha",
        json={"token": token, "nova_senha": "outra-senha-segura-789"},
    ).status_code == 400


def test_redefinicao_informa_quando_o_brevo_nao_esta_configurado(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(
        rota_autenticacao,
        "get_settings",
        lambda: Settings(jwt_secret="test-secret-that-is-at-least-32-bytes-long"),
    )

    response = client.post(
        "/api/v1/auth/solicitar-redefinicao-senha",
        json={"email": "oficina@example.com"},
    )

    assert response.status_code == 503
    assert response.json()["detail"] == "A recuperação de senha ainda não está configurada."


def test_redefinicao_rejeita_senha_curta(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/redefinir-senha",
        json={"token": "token-invalido-com-tamanho-suficiente-123456", "nova_senha": "curta"},
    )

    assert response.status_code == 422
