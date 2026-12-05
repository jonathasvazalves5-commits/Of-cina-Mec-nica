import json
from io import BytesIO

from app.config import Settings
from app.services import email as servico_email


def test_email_de_redefinicao_usa_a_api_https_do_brevo(monkeypatch) -> None:
    requisicoes: list[tuple[str, int, dict[str, str], dict[str, object]]] = []

    def capturar_requisicao(requisicao, timeout):
        cabecalhos = dict(requisicao.header_items())
        conteudo = json.loads(requisicao.data.decode("utf-8"))
        requisicoes.append((requisicao.full_url, timeout, cabecalhos, conteudo))
        return BytesIO(b'{"messageId":"teste"}')

    monkeypatch.setattr(servico_email, "urlopen", capturar_requisicao)
    configuracoes = Settings(
        jwt_secret="test-secret-that-is-at-least-32-bytes-long",
        chave_api_brevo="chave-de-teste",
        email_remetente="oficina@example.com",
    )

    servico_email.enviar_email_redefinicao(
        "cliente@example.com",
        "12345678",
        configuracoes,
    )

    endereco, tempo_limite, cabecalhos, conteudo = requisicoes[0]
    assert endereco == "https://api.brevo.com/v3/smtp/email"
    assert tempo_limite == 15
    assert cabecalhos["Api-key"] == "chave-de-teste"
    assert conteudo["to"] == [{"email": "cliente@example.com"}]
    assert "12345678" in conteudo["textContent"]
    assert "10 minutos" in conteudo["textContent"]
