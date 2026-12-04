import json
from urllib.request import Request, urlopen

from app.config import Settings


class FalhaNoEnvioDeEmail(Exception):
    pass


def enviar_email_redefinicao(
    destinatario: str,
    link_redefinicao: str,
    configuracoes: Settings,
) -> None:
    if configuracoes.chave_api_brevo is None or not configuracoes.email_remetente:
        raise FalhaNoEnvioDeEmail("O envio de e-mail não está configurado.")

    conteudo = (
        "Recebemos um pedido para redefinir a senha da sua conta Oficina Pro.\n\n"
        f"Use este link em até 30 minutos: {link_redefinicao}\n\n"
        "Se você não solicitou a redefinição, ignore esta mensagem."
    )
    payload = {
        "sender": {"name": "Oficina Pro", "email": configuracoes.email_remetente},
        "to": [{"email": destinatario}],
        "subject": "Redefinição de senha da Oficina Pro",
        "textContent": conteudo,
    }
    requisicao = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "accept": "application/json",
            "api-key": configuracoes.chave_api_brevo.get_secret_value(),
            "content-type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(requisicao, timeout=15):
            return
    except OSError as error:
        raise FalhaNoEnvioDeEmail("O provedor não conseguiu enviar a mensagem.") from error
