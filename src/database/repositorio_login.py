import hashlib
import hmac
import secrets
import time
from typing import Any, cast

from sqlalchemy import ColumnElement, CursorResult, Update, delete, func, select, update
from sqlalchemy.orm import Session

from src.core.settings import settings
from src.database.models.login import LoginCodigo, Sessao

VALIDADE_CODIGO_SEGUNDOS = 10 * 60
MAX_TENTATIVAS = 5

JANELA_SEGUNDOS = 15 * 60
# Por email E IP: quem abusa do email de outra pessoa só bloqueia a si mesmo
MAX_PEDIDOS_POR_EMAIL_E_IP = 3
MAX_PEDIDOS_POR_IP = 10
# Teto por email vindo de muitos IPs: limita envio em massa e adivinhação
# (60 x 5 tentativas por dia em 1 milhão de códigos)
MAX_PEDIDOS_POR_EMAIL = 20
MAX_PEDIDOS_POR_EMAIL_DIA = 60
# Teto geral: qualquer email pode pedir código, e o Gmail bloqueia a conta que
# passa de cerca de 500 envios por dia
MAX_PEDIDOS_DIA = 300

# Número fixo da trava consultiva do PostgreSQL
_TRAVA_PEDIDOS = 20261130

DIA_SEGUNDOS = 24 * 60 * 60


class MuitosPedidos(RuntimeError):
    """Limite de pedidos de código atingido."""


def normalizar_email(email: str) -> str:
    return email.strip().lower()


def _hmac(contexto: str, valor: str) -> str:
    # HMAC (e não SHA-256 puro): um código de 6 dígitos é curto e seria
    # descoberto por tentativa se a tabela vazasse. O contexto impede que um
    # hash de um campo valha em outro.
    return hmac.new(
        settings.SECRET_KEY.encode(),
        f"{contexto}:{valor}".encode(),
        hashlib.sha256,
    ).hexdigest()


def _linhas_alteradas(db: Session, comando: Update) -> int:
    resultado = cast(CursorResult[Any], db.execute(comando))
    db.commit()
    return resultado.rowcount


def _contar(db: Session, desde: int, *filtros: ColumnElement[bool]) -> int:
    return db.scalar(
        select(func.count())
        .select_from(LoginCodigo)
        .where(LoginCodigo.criado_em > desde, *filtros),
    ) or 0


def _limite_atingido(db: Session, agora: int, email_hash: str, ip_hash: str) -> bool:
    janela = agora - JANELA_SEGUNDOS
    do_email = LoginCodigo.email_hash == email_hash
    do_ip = LoginCodigo.ip_hash == ip_hash
    return (
        _contar(db, janela, do_email, do_ip) >= MAX_PEDIDOS_POR_EMAIL_E_IP
        or _contar(db, janela, do_ip) >= MAX_PEDIDOS_POR_IP
        or _contar(db, janela, do_email) >= MAX_PEDIDOS_POR_EMAIL
        or _contar(db, agora - DIA_SEGUNDOS, do_email) >= MAX_PEDIDOS_POR_EMAIL_DIA
        or _contar(db, agora - DIA_SEGUNDOS) >= MAX_PEDIDOS_DIA
    )


def criar_codigo(db: Session, email: str, ip: str) -> tuple[str, str]:
    """
    Registra um pedido e devolve (identificador do pedido, código a enviar).

    O identificador vai para um cookie de quem pediu. O código em texto só
    existe neste retorno.
    """

    email = normalizar_email(email)
    agora = int(time.time())
    email_hash = _hmac("email", email)
    ip_hash = _hmac("ip", ip)

    # Um pedido por vez até o commit: sem isso, uma rajada passaria inteira
    # entre a contagem e a gravação. (SQLite, nos testes, já serializa escrita.)
    if db.get_bind().dialect.name == "postgresql":
        db.execute(select(func.pg_advisory_xact_lock(_TRAVA_PEDIDOS)))

    _apagar_vencidos(db, agora)

    if _limite_atingido(db, agora, email_hash, ip_hash):
        db.commit()
        raise MuitosPedidos

    pedido = secrets.token_urlsafe(32)

    codigo = f"{secrets.randbelow(1_000_000):06d}"

    db.add(
        LoginCodigo(
            email_hash=email_hash,
            ip_hash=ip_hash,
            pedido_hash=_hmac("pedido", pedido),
            codigo_hash=_hmac("codigo", f"{email}:{codigo}"),
            tentativas=0,
            criado_em=agora,
            expira_em=agora + VALIDADE_CODIGO_SEGUNDOS,
        ),
    )
    db.commit()

    return pedido, codigo


def conferir_codigo(db: Session, pedido_token: str, email: str, codigo: str) -> bool:
    """
    Confere o código do pedido feito por este navegador e o consome se certo.
    Quem não tem o cookie do pedido não usa nem gasta as tentativas dele.

    A tentativa é contada por um UPDATE condicional antes da comparação:
    requisições simultâneas não passam do limite de tentativas.
    """

    email = normalizar_email(email)
    agora = int(time.time())

    pedido = db.scalar(
        select(LoginCodigo).where(
            LoginCodigo.pedido_hash == _hmac("pedido", pedido_token),
            LoginCodigo.email_hash == _hmac("email", email),
        ),
    )
    if pedido is None:
        return False

    contou = _linhas_alteradas(
        db,
        update(LoginCodigo)
        .where(
            LoginCodigo.id == pedido.id,
            LoginCodigo.usado_em.is_(None),
            LoginCodigo.expira_em > agora,
            LoginCodigo.tentativas < MAX_TENTATIVAS,
        )
        .values(tentativas=LoginCodigo.tentativas + 1),
    )
    if contou != 1:
        return False

    esperado = _hmac("codigo", f"{email}:{codigo}")
    if not hmac.compare_digest(pedido.codigo_hash, esperado):
        return False

    consumiu = _linhas_alteradas(
        db,
        update(LoginCodigo)
        .where(LoginCodigo.id == pedido.id, LoginCodigo.usado_em.is_(None))
        .values(usado_em=agora),
    )

    return consumiu == 1


def criar_sessao(db: Session, email: str, segundos: int) -> str:
    token = secrets.token_urlsafe(32)
    agora = int(time.time())
    db.add(
        Sessao(
            token_hash=_hmac("sessao", token),
            email=normalizar_email(email),
            criado_em=agora,
            expira_em=agora + segundos,
        ),
    )
    db.commit()
    return token


def buscar_sessao(db: Session, token: str) -> Sessao | None:
    return db.scalar(
        select(Sessao).where(
            Sessao.token_hash == _hmac("sessao", token),
            Sessao.expira_em > int(time.time()),
        ),
    )


def encerrar_sessao(db: Session, token: str) -> None:
    db.execute(delete(Sessao).where(Sessao.token_hash == _hmac("sessao", token)))
    db.commit()


def _apagar_vencidos(db: Session, agora: int) -> None:
    db.execute(delete(LoginCodigo).where(LoginCodigo.criado_em < agora - DIA_SEGUNDOS))
    db.execute(delete(Sessao).where(Sessao.expira_em < agora))
