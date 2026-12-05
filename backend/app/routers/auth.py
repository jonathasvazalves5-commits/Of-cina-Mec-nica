import hashlib
import hmac
import logging
import secrets
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_session
from app.models import TokenRedefinicaoSenha, User
from app.schemas import (
    AuthToken,
    MensagemResposta,
    RedefinicaoSenha,
    SolicitacaoRedefinicaoSenha,
    UserLogin,
    UserRead,
    UserRegister,
)
from app.security import create_access_token, get_current_user, hash_password, verify_password
from app.services.email import FalhaNoEnvioDeEmail, enviar_email_redefinicao

router = APIRouter(prefix="/api/v1/auth", tags=["autenticacao"])
logger = logging.getLogger(__name__)


def _data_hora_utc(valor: datetime) -> datetime:
    return valor.replace(tzinfo=UTC) if valor.tzinfo is None else valor.astimezone(UTC)


def _resposta_generica_redefinicao() -> MensagemResposta:
    return MensagemResposta(
        mensagem="Se houver uma conta com esse e-mail, enviaremos um código de recuperação."
    )


def _hash_codigo_redefinicao(codigo: str, segredo: str) -> str:
    conteudo = f"redefinicao-senha:{codigo}".encode()
    return hmac.new(segredo.encode("utf-8"), conteudo, hashlib.sha256).hexdigest()


@router.post("/register", response_model=AuthToken, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, session: Session = Depends(get_session)) -> AuthToken:
    user = User(
        email=str(payload.email).strip().lower(),
        hashed_password=hash_password(payload.password),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Já existe uma conta com este e-mail.",
        ) from None
    session.refresh(user)
    return AuthToken(access_token=create_access_token(user.id))


@router.post("/login", response_model=AuthToken)
def login(payload: UserLogin, session: Session = Depends(get_session)) -> AuthToken:
    email = str(payload.email).strip().lower()
    user = session.scalar(select(User).where(User.email == email))
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="E-mail ou senha inválidos.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return AuthToken(access_token=create_access_token(user.id))


@router.get("/me", response_model=UserRead)
def read_current_user(current_user: User = Depends(get_current_user)) -> User:
    return current_user


@router.post(
    "/solicitar-redefinicao-senha",
    response_model=MensagemResposta,
    status_code=status.HTTP_202_ACCEPTED,
)
def solicitar_redefinicao_senha(
    payload: SolicitacaoRedefinicaoSenha,
    session: Session = Depends(get_session),
) -> MensagemResposta:
    configuracoes = get_settings()
    if (
        configuracoes.chave_api_brevo is None
        or not configuracoes.chave_api_brevo.get_secret_value().strip()
        or not configuracoes.email_remetente
        or not configuracoes.email_remetente.strip()
    ):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "O envio de recuperação não está configurado. "
                "No Render, configure BREVO_API_KEY e EMAIL_REMETENTE."
            ),
        )

    email = str(payload.email).strip().lower()
    usuario = session.scalar(select(User).where(User.email == email).with_for_update())
    if usuario is None:
        return _resposta_generica_redefinicao()

    agora = datetime.now(UTC)
    ultimo_token = session.scalar(
        select(TokenRedefinicaoSenha)
        .where(TokenRedefinicaoSenha.usuario_id == usuario.id)
        .order_by(TokenRedefinicaoSenha.criado_em.desc())
        .limit(1)
    )
    if (
        ultimo_token is not None
        and agora - _data_hora_utc(ultimo_token.criado_em) < timedelta(minutes=1)
    ):
        return _resposta_generica_redefinicao()

    session.execute(
        update(TokenRedefinicaoSenha)
        .where(
            TokenRedefinicaoSenha.usuario_id == usuario.id,
            TokenRedefinicaoSenha.usado_em.is_(None),
        )
        .values(usado_em=agora)
    )
    codigo = f"{secrets.randbelow(100_000_000):08d}"
    registro = TokenRedefinicaoSenha(
        usuario_id=usuario.id,
        hash_token=_hash_codigo_redefinicao(
            codigo,
            configuracoes.jwt_secret.get_secret_value(),
        ),
        expira_em=agora + timedelta(minutes=10),
    )
    session.add(registro)
    session.commit()

    try:
        enviar_email_redefinicao(email, codigo, configuracoes)
    except FalhaNoEnvioDeEmail as error:
        session.delete(registro)
        session.commit()
        logger.exception("Falha no envio do e-mail de redefinição de senha.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível enviar o e-mail. Tente novamente mais tarde.",
        ) from error

    return _resposta_generica_redefinicao()


@router.post(
    "/redefinir-senha",
    response_model=MensagemResposta,
)
def redefinir_senha(
    payload: RedefinicaoSenha,
    session: Session = Depends(get_session),
) -> MensagemResposta:
    email = str(payload.email).strip().lower()
    usuario = session.scalar(select(User).where(User.email == email))
    if usuario is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O código é inválido ou expirou. Solicite outro código.",
        )

    registro = session.scalar(
        select(TokenRedefinicaoSenha).where(
            TokenRedefinicaoSenha.usuario_id == usuario.id,
            TokenRedefinicaoSenha.usado_em.is_(None),
        ).order_by(TokenRedefinicaoSenha.criado_em.desc()).limit(1).with_for_update()
    )
    agora = datetime.now(UTC)
    if (
        registro is None
        or _data_hora_utc(registro.expira_em) <= agora
        or registro.tentativas >= 5
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O código é inválido ou expirou. Solicite outro código.",
        )

    hash_codigo = _hash_codigo_redefinicao(
        payload.codigo,
        get_settings().jwt_secret.get_secret_value(),
    )
    if not hmac.compare_digest(registro.hash_token, hash_codigo):
        registro.tentativas += 1
        if registro.tentativas >= 5:
            registro.usado_em = agora
        session.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="O código é inválido ou expirou. Solicite outro código.",
        )

    usuario.hashed_password = hash_password(payload.nova_senha)
    registro.usado_em = agora
    session.execute(
        update(TokenRedefinicaoSenha)
        .where(
            TokenRedefinicaoSenha.usuario_id == usuario.id,
            TokenRedefinicaoSenha.id != registro.id,
            TokenRedefinicaoSenha.usado_em.is_(None),
        )
        .values(usado_em=agora)
    )
    session.commit()
    return MensagemResposta(mensagem="Senha redefinida com sucesso. Faça login novamente.")
