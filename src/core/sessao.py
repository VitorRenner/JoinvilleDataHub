from dataclasses import dataclass
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from src.core.settings import settings
from src.database.conexao import get_db
from src.database.repositorio_login import buscar_sessao

COOKIE_SESSAO = "jdh_sessao"
COOKIE_PEDIDO = "jdh_pedido"


def nome_cookie(base: str) -> str:
    # __Host- obriga o navegador a exigir Secure, Path=/ e nenhum Domain
    return base if settings.em_desenvolvimento else f"__Host-{base}"


@dataclass(frozen=True)
class SessaoAtiva:
    email: str
    expira_em: int


def exigir_sessao(request: Request, db: Session = Depends(get_db)) -> SessaoAtiva:
    token = request.cookies.get(nome_cookie(COOKIE_SESSAO))
    sessao = buscar_sessao(db, token) if token and settings.SECRET_KEY else None
    if sessao is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Entre com seu email para continuar.",
        )
    return SessaoAtiva(email=sessao.email, expira_em=sessao.expira_em)


def exigir_sessao_na_leitura(request: Request, db: Session = Depends(get_db)) -> None:
    """
    Para routers que também têm escrita: as escritas já exigem o token de
    uso único (mais forte que a sessão) e são feitas fora do navegador.
    """

    if request.method == "GET":
        exigir_sessao(request, db)


def exigir_mesma_origem(request: Request) -> None:
    """
    Segunda barreira contra CSRF, além do SameSite=Strict: se o navegador
    mandou Origin, ele precisa ser o mesmo host que recebeu o pedido.
    """

    origem = request.headers.get("origin")
    if origem and urlsplit(origem).netloc != request.headers.get("host"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Origem não permitida.",
        )
