from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    HTTPException,
    Request,
    Response,
    status,
)
from sqlalchemy.orm import Session

from src.core.email import email_descartavel, enviar_codigo, envio_configurado
from src.core.rede import ip_do_cliente
from src.core.sessao import (
    COOKIE_PEDIDO,
    COOKIE_SESSAO,
    SessaoAtiva,
    exigir_mesma_origem,
    exigir_sessao,
    nome_cookie,
)
from src.core.settings import settings
from src.database import repositorio_login
from src.database.conexao import get_db
from src.schemas.auth import (
    CodigoRequest,
    EntrarRequest,
    MensagemResponse,
    UsuarioResponse,
)

router = APIRouter()

TAMANHO_MINIMO_CHAVE = 32


def _gravar_cookie(response: Response, base: str, valor: str, segundos: int) -> None:
    response.set_cookie(
        nome_cookie(base),
        valor,
        max_age=segundos,
        httponly=True,
        samesite="strict",
        secure=not settings.em_desenvolvimento,
    )


def _apagar_cookie(response: Response, base: str) -> None:
    response.delete_cookie(
        nome_cookie(base),
        httponly=True,
        samesite="strict",
        secure=not settings.em_desenvolvimento,
    )


def exigir_login_configurado() -> None:
    # Dizer o motivo evita a espera por um código que nunca chegaria
    # Chave de exemplo é pública: tolerada só na máquina de quem desenvolve
    chave_de_exemplo = settings.SECRET_KEY.upper().startswith("CHANGE_ME")
    if len(settings.SECRET_KEY) < TAMANHO_MINIMO_CHAVE or (
        chave_de_exemplo and not settings.em_desenvolvimento
    ):
        falta = "SECRET_KEY"
    elif not (envio_configurado() or settings.em_desenvolvimento):
        falta = "SMTP_USUARIO e SMTP_SENHA_APP"
    else:
        return

    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail=f"Login não configurado no servidor: falta {falta} no .env.",
    )


@router.post(
    "/codigo",
    response_model=MensagemResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Pede um código de acesso por email",
    dependencies=[Depends(exigir_mesma_origem), Depends(exigir_login_configurado)],
)
def pedir_codigo(
    dados: CodigoRequest,
    request: Request,
    response: Response,
    tarefas: BackgroundTasks,
    db: Session = Depends(get_db),
) -> MensagemResponse:
    if email_descartavel(dados.email):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Use um email permanente: caixas temporárias não são aceitas.",
        )

    ip = ip_do_cliente(request)
    try:
        pedido, codigo = repositorio_login.criar_codigo(db, dados.email, ip)
    except repositorio_login.MuitosPedidos as exc:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Muitos pedidos de código. Aguarde 15 minutos.",
        ) from exc

    _gravar_cookie(
        response,
        COOKIE_PEDIDO,
        pedido,
        repositorio_login.VALIDADE_CODIGO_SEGUNDOS,
    )

    tarefas.add_task(
        enviar_codigo,
        repositorio_login.normalizar_email(dados.email),
        codigo,
    )

    if not envio_configurado():
        # Só acontece em desenvolvimento
        return MensagemResponse(
            mensagem=(
                "Envio de email não configurado: o código está no terminal do servidor."
            ),
        )

    return MensagemResponse(
        mensagem="Código enviado. Se não chegar em instantes, confira o spam.",
    )


@router.post(
    "/entrar",
    response_model=UsuarioResponse,
    summary="Troca o código por uma sessão",
    dependencies=[Depends(exigir_mesma_origem), Depends(exigir_login_configurado)],
)
def entrar(
    dados: EntrarRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UsuarioResponse:
    pedido = request.cookies.get(nome_cookie(COOKIE_PEDIDO))
    if not pedido or not repositorio_login.conferir_codigo(
        db,
        pedido,
        dados.email,
        dados.codigo,
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Código inválido ou vencido.",
        )

    segundos = settings.AUTH_SESSAO_HORAS * 3600
    token = repositorio_login.criar_sessao(db, dados.email, segundos)
    sessao = repositorio_login.buscar_sessao(db, token)
    if sessao is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED)

    _gravar_cookie(response, COOKIE_SESSAO, token, segundos)
    _apagar_cookie(response, COOKIE_PEDIDO)
    return UsuarioResponse(email=sessao.email, expira_em=sessao.expira_em)


@router.post(
    "/sair",
    response_model=MensagemResponse,
    summary="Encerra a sessão",
    dependencies=[Depends(exigir_mesma_origem)],
)
def sair(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> MensagemResponse:
    token = request.cookies.get(nome_cookie(COOKIE_SESSAO))
    if token and settings.SECRET_KEY:
        repositorio_login.encerrar_sessao(db, token)
    _apagar_cookie(response, COOKIE_SESSAO)
    return MensagemResponse(mensagem="Sessão encerrada.")


@router.get(
    "/eu",
    response_model=UsuarioResponse,
    summary="Quem está conectado",
)
def eu(sessao: SessaoAtiva = Depends(exigir_sessao)) -> UsuarioResponse:
    return UsuarioResponse(email=sessao.email, expira_em=sessao.expira_em)
