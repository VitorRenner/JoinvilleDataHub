import logging
import time
from collections.abc import Callable

from sqlalchemy import update
from sqlalchemy.exc import SQLAlchemyError

from src.database.conexao import SessionLocal
from src.database.models import ExecucaoEtl

logger = logging.getLogger(__name__)


def executar_registrando(fonte: str, atualizar: Callable[[], int]) -> None:
    """
    Roda a atualização e grava início, fim e resultado.

    Falha ao gravar o histórico não impede a atualização; falha da
    atualização é registrada e relançada para quem chamou.
    """

    execucao_id = _iniciar(fonte)
    try:
        registros = atualizar()
    except Exception as exc:
        _finalizar(execucao_id, situacao="erro", erro=type(exc).__name__[:100])
        raise
    _finalizar(execucao_id, situacao="sucesso", registros=registros)


def fechar_abertas() -> None:
    """Processo morto no meio de uma atualização deixa a linha aberta."""

    with SessionLocal() as db:
        db.execute(
            update(ExecucaoEtl)
            .where(ExecucaoEtl.situacao == "executando")
            .values(situacao="interrompida", fim=int(time.time())),
        )
        db.commit()


def _iniciar(fonte: str) -> int | None:
    try:
        with SessionLocal() as db:
            execucao = ExecucaoEtl(
                fonte=fonte,
                situacao="executando",
                inicio=int(time.time()),
            )
            db.add(execucao)
            db.commit()
            return execucao.id
    except SQLAlchemyError:
        logger.exception("Não foi possível registrar o início da execução.")
        return None


def _finalizar(execucao_id: int | None, **valores: str | int) -> None:
    if execucao_id is None:
        return
    try:
        with SessionLocal() as db:
            db.execute(
                update(ExecucaoEtl)
                .where(ExecucaoEtl.id == execucao_id)
                .values(fim=int(time.time()), **valores),
            )
            db.commit()
    except SQLAlchemyError:
        logger.exception("Não foi possível registrar o fim da execução.")
