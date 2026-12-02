"""
Roda UMA atualização e sai. Usado pelo agendamento do GitHub Actions, já que
na Vercel não existe processo contínuo para o APScheduler.

Uso:
    uv run python -m src.scheduler.executar caged

Código de saída 1 se a atualização falhar, para o job aparecer vermelho.
"""

import argparse
import importlib
import logging
import sys

from src.core.logging import configurar_logging
from src.scheduler.agenda import AGENDA

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    fontes = {automacao.fonte: automacao for automacao in AGENDA}
    parser = argparse.ArgumentParser(description="Roda uma atualização.")
    parser.add_argument("fonte", choices=sorted(fontes))
    automacao = fontes[parser.parse_args(argv).fonte]

    configurar_logging()

    def atualizar() -> int:
        modulo = importlib.import_module(automacao.modulo)
        return int(getattr(modulo, automacao.funcao)())

    try:
        # Import aqui: erro no banco ou nos modelos vira saída 1, não traceback solto
        from src.services.execucoes import executar_registrando

        executar_registrando(automacao.fonte, atualizar)
    except Exception:
        logger.exception("Falha na atualização: %s.", automacao.nome)
        return 1
    logger.info("Atualização concluída: %s.", automacao.nome)
    return 0


if __name__ == "__main__":
    sys.exit(main())
