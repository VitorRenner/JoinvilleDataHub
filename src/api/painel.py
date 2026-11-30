from pathlib import Path

from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

PASTA = Path(__file__).resolve().parents[2] / "frontend" / "dist"


class Painel(StaticFiles):
    """
    Front compilado. Rota que não é arquivo (ex.: /painel/caged) devolve o
    index.html, para o React resolver; arquivo inexistente em assets dá 404.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            resposta = await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or path.startswith("assets"):
                raise
            path = "index.html"
            resposta = await super().get_response(path, scope)

        # Arquivos em assets têm hash no nome; o resto precisa ser revalidado
        resposta.headers["Cache-Control"] = (
            "public, max-age=31536000, immutable"
            if path.startswith("assets")
            else "no-cache"
        )
        return resposta
