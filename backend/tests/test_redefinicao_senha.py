from fastapi.testclient import TestClient

from app.config import Settings
from app.routers import auth as rota_autenticacao


def configuracoes_email() -> Settings:
    return Settings(
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        chave_api_brevo="chave-de-teste",
        email_remetente="oficina@example.com",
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
        lambda destinatario, codigo, configuracoes: emails_enviados.append(
            (destinatario, codigo)
        ),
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
    codigo = emails_enviados[0][1]
    assert len(codigo) == 8
    assert codigo.isdigit()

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
        json={
            "email": "oficina@example.com",
            "codigo": codigo,
            "nova_senha": "senha-nova-segura-456",
        },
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
        json={
            "email": "oficina@example.com",
            "codigo": codigo,
            "nova_senha": "outra-senha-segura-789",
        },
    ).status_code == 400


def test_codigo_e_bloqueado_apos_cinco_tentativas(
    client: TestClient,
    monkeypatch,
) -> None:
    monkeypatch.setattr(rota_autenticacao, "get_settings", configuracoes_email)
    emails_enviados: list[str] = []
    monkeypatch.setattr(
        rota_autenticacao,
        "enviar_email_redefinicao",
        lambda destinatario, codigo, configuracoes: emails_enviados.append(codigo),
    )
    client.post(
        "/api/v1/auth/register",
        json={"email": "oficina@example.com", "password": "senha-antiga-segura-123"},
    )
    client.post(
        "/api/v1/auth/solicitar-redefinicao-senha",
        json={"email": "oficina@example.com"},
    )
    codigo_errado = "00000000" if emails_enviados[0] != "00000000" else "00000001"

    for _ in range(5):
        response = client.post(
            "/api/v1/auth/redefinir-senha",
            json={
                "email": "oficina@example.com",
                "codigo": codigo_errado,
                "nova_senha": "senha-nova-segura-456",
            },
        )
        assert response.status_code == 400

    response = client.post(
        "/api/v1/auth/redefinir-senha",
        json={
            "email": "oficina@example.com",
            "codigo": emails_enviados[0],
            "nova_senha": "senha-nova-segura-456",
        },
    )
    assert response.status_code == 400
    assert client.post(
        "/api/v1/auth/login",
        json={"email": "oficina@example.com", "password": "senha-antiga-segura-123"},
    ).status_code == 200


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
    assert response.json()["detail"] == (
        "O envio de recuperação não está configurado. "
        "No Render, configure BREVO_API_KEY e EMAIL_REMETENTE."
    )


def test_redefinicao_rejeita_senha_curta(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/auth/redefinir-senha",
        json={
            "email": "oficina@example.com",
            "codigo": "12345678",
            "nova_senha": "curta",
        },
    )

    assert response.status_code == 422
