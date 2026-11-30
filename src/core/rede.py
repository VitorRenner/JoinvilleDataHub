import os

from fastapi import Request


def ip_do_cliente(request: Request) -> str:
    """
    IP usado nos limites de pedido.

    No Cloud Run (K_SERVICE existe) quem conecta é o proxy do Google, que
    acrescenta o IP real no FIM do X-Forwarded-For. O começo do cabeçalho é
    escrito pelo cliente e não serve. Fora dali o cabeçalho é ignorado.
    """

    if os.getenv("K_SERVICE"):
        repassados = request.headers.get("x-forwarded-for", "")
        ultimo = repassados.rpartition(",")[2].strip()
        if ultimo:
            return ultimo
    return request.client.host if request.client else "desconhecido"
