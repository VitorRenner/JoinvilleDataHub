import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy import text

from src.api.painel import PASTA as PASTA_PAINEL
from src.api.painel import Painel
from src.api.routers import auth, caged
from src.core.cabecalhos import CabecalhosDeSeguranca
from src.core.logging import configurar_logging
from src.core.sessao import exigir_sessao, exigir_sessao_na_leitura
from src.core.settings import settings
from src.database.conexao import engine

API_TITLE = settings.API_TITLE
API_DESCRIPTION = settings.API_DESCRIPTION
API_VERSION = settings.API_VERSION

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """
    Executa ações durante inicialização e encerramento da aplicação.

    O scheduler NÃO roda aqui: ele tem processo próprio
    (python -m src.scheduler.run), para não duplicar jobs entre
    os workers do gunicorn.
    """
    configurar_logging()
    yield


app = FastAPI(
    title=API_TITLE,
    description=API_DESCRIPTION,
    version=API_VERSION,
    lifespan=lifespan,
    # Recriados abaixo, atrás do login
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    # A API não usa cookies nem sessão: sem credenciais no CORS
    allow_credentials=False,
    # Só o que a API expõe, em vez de liberar qualquer método e header
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type", "X-API-Token"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(CabecalhosDeSeguranca)


@app.exception_handler(RequestValidationError)
def dados_invalidos(_: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Igual ao 422 padrão, sem devolver o que foi enviado: pode ser email ou
    código, e texto Unicode inválido quebraria a própria resposta.
    """

    erros = [
        {"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in exc.errors()
    ]
    return JSONResponse({"detail": jsonable_encoder(erros)}, status_code=422)


SO_COM_LOGIN = [Depends(exigir_sessao)]


app.include_router(
    auth.router,
    prefix="/auth",
    tags=["Login"],
)

AUTOMACOES_DISPONIVEL = False

try:
    from src.api.routers import automacoes

    app.include_router(
        automacoes.router,
        prefix="/automacoes",
        tags=["Automações"],
        dependencies=SO_COM_LOGIN,
    )

    AUTOMACOES_DISPONIVEL = True

except Exception:
    logger.exception(
        "Router das automações indisponível. A API segue sem a rota /automacoes.",
    )


app.include_router(
    caged.router,
    prefix="/caged",
    tags=["CAGED"],
    dependencies=[Depends(exigir_sessao_na_leitura)],
)

IBGE_DISPONIVEL = False

try:
    from src.api.routers import ibge

    app.include_router(
        ibge.router,
        prefix="/ibge",
        tags=["IBGE"],
        dependencies=SO_COM_LOGIN,
    )

    IBGE_DISPONIVEL = True

except Exception:
    logger.exception(
        "Router do IBGE indisponível. A API segue sem a rota /ibge.",
    )


# Registro protegido: o import do router do CEMPRE fica DENTRO do try.
# Se algo no código do CEMPRE quebrar, a API sobe mesmo assim, só sem
# a rota /cempre, e o CAGED segue funcionando normalmente.
CEMPRE_DISPONIVEL = False

try:
    from src.api.routers import cempre

    app.include_router(
        cempre.router,
        prefix="/cempre",
        tags=["CEMPRE"],
        dependencies=SO_COM_LOGIN,
    )

    CEMPRE_DISPONIVEL = True

except Exception:
    logger.exception(
        "Router do CEMPRE indisponível. A API segue sem a rota /cempre.",
    )


# Registro protegido da RFB, mesmo padrão do CEMPRE: se o código da RFB
# quebrar no import, a API sobe sem a rota /rfb e as outras seguem normais.
RFB_DISPONIVEL = False

try:
    from src.api.routers import rfb

    app.include_router(
        rfb.router,
        prefix="/rfb",
        tags=["RFB"],
        dependencies=SO_COM_LOGIN,
    )

    RFB_DISPONIVEL = True

except Exception:
    logger.exception(
        "Router da RFB indisponível. A API segue sem a rota /rfb.",
    )


# Registro protegido do agente: falha no SDK do LLM não derruba os dados.
AGENTE_DISPONIVEL = False

try:
    from src.api.routers import agente

    app.include_router(
        agente.router,
        prefix="/perguntar",
        tags=["Agente (IA)"],
        dependencies=SO_COM_LOGIN,
    )

    AGENTE_DISPONIVEL = True

except Exception:
    logger.exception(
        "Router do agente indisponível. A API segue sem a rota /perguntar.",
    )


@app.get("/openapi.json", include_in_schema=False, dependencies=SO_COM_LOGIN)
def openapi_com_login() -> dict:
    return app.openapi()


@app.get("/docs", include_in_schema=False, dependencies=SO_COM_LOGIN)
def swagger_com_login() -> HTMLResponse:
    return get_swagger_ui_html(openapi_url="/openapi.json", title=API_TITLE)


if PASTA_PAINEL.is_dir():
    app.mount("/painel", Painel(directory=PASTA_PAINEL, html=True), name="painel")


@app.get(
    "/",
    summary="Informações da API",
)
def root() -> dict:
    """
    Retorna informações básicas da API.
    """

    endpoints = {
        "caged": "/caged",
    }

    if AUTOMACOES_DISPONIVEL:
        endpoints["automacoes"] = "/automacoes"

    if IBGE_DISPONIVEL:
        endpoints["ibge"] = "/ibge"

    if CEMPRE_DISPONIVEL:
        endpoints["cempre"] = "/cempre"

    if RFB_DISPONIVEL:
        endpoints["rfb"] = "/rfb"

    if AGENTE_DISPONIVEL:
        endpoints["perguntar"] = "/perguntar"

    return {
        "name": API_TITLE,
        "version": API_VERSION,
        "docs": "/docs",
        "endpoints": endpoints,
    }


@app.get(
    "/health",
    summary="Status da aplicação",
)
def health_check(response: Response) -> dict:
    """
    Verifica se a aplicação e o banco de dados estão disponíveis.
    """

    try:
        with engine.connect() as conexao:
            conexao.execute(text("SELECT 1"))

        database_status = "connected"

    except Exception:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        database_status = "unavailable"

    return {
        "status": "healthy" if database_status == "connected" else "unhealthy",
        "application": API_TITLE,
        "version": API_VERSION,
        "scheduler": "processo separado (src.scheduler.run)",
        "database": database_status,
    }
