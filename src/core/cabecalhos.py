from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.core.settings import settings

_CSP = (
    "default-src 'self'; img-src 'self' data:; object-src 'none'; "
    "base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
)
# O Swagger do FastAPI carrega a interface do jsDelivr e usa script embutido
_CSP_SWAGGER = (
    "default-src 'self'; img-src 'self' data: https://fastapi.tiangolo.com; "
    "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
)


class CabecalhosDeSeguranca:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        caminho = scope["path"]

        async def enviar(mensagem: Message) -> None:
            if mensagem["type"] == "http.response.start":
                h = MutableHeaders(scope=mensagem)
                h["X-Content-Type-Options"] = "nosniff"
                h["Referrer-Policy"] = "no-referrer"
                h["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
                h["Content-Security-Policy"] = (
                    _CSP_SWAGGER if caminho == "/docs" else _CSP
                )
                if not settings.em_desenvolvimento:
                    h["Strict-Transport-Security"] = "max-age=31536000"
                # Dados atrás de login não ficam em cache; o painel define o seu
                if not caminho.startswith("/painel"):
                    h["Cache-Control"] = "no-store"
            await send(mensagem)

        await self.app(scope, receive, enviar)
