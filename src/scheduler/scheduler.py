import importlib
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from src.scheduler.agenda import AGENDA, FUSO, Automacao

logger = logging.getLogger(__name__)

# Um único scheduler (o "técnico") para todas as fontes. Cada fonte tem o
# seu próprio job.
# timezone: o container roda em UTC. Sem isso, "3h" viraria meia-noite
# no horário de Brasília.
scheduler = BackgroundScheduler(timezone=FUSO)


def _executar(automacao: Automacao) -> None:
    """
    Executa a atualização de uma fonte de forma isolada.

    Os imports ficam aqui dentro (e não no topo do arquivo) para que um erro
    no código da fonte ou dos modelos não impeça o scheduler, e os outros
    jobs, de subir.
    O erro é registrado no log e não é relançado.
    """

    def atualizar() -> int:
        modulo = importlib.import_module(automacao.modulo)
        return int(getattr(modulo, automacao.funcao)())

    try:
        from src.services.execucoes import executar_registrando

        executar_registrando(automacao.fonte, atualizar)

    except Exception:
        logger.exception(
            "Falha na atualização automática: %s.",
            automacao.nome,
        )


def _fechar_execucoes_abertas() -> None:
    """Este é o único scheduler: ao iniciar, nada pode estar em execução."""

    try:
        from src.services.execucoes import fechar_abertas

        fechar_abertas()

    except Exception:
        logger.exception("Falha ao fechar execuções antigas.")


def iniciar_scheduler() -> None:
    """
    Inicia o scheduler caso ele ainda não esteja rodando.
    """

    if scheduler.running:
        logger.info(
            "O scheduler já está em execução.",
        )
        return

    try:
        # Gatilho "cron" (horário fixo no calendário) em vez de "interval":
        # um intervalo recomeça do zero a cada reinício do processo e, se
        # ele reiniciar com frequência, o job nunca roda.
        _fechar_execucoes_abertas()

        # max_instances=1: o download da RFB tem vários GB e pode levar horas;
        # impede que uma nova execução comece enquanto a anterior ainda roda.
        for automacao in AGENDA:
            scheduler.add_job(
                _executar,
                trigger=automacao.gatilho,
                args=[automacao],
                id=f"atualizacao_{automacao.fonte}",
                name=f"Atualização automática: {automacao.nome}",
                max_instances=1,
                replace_existing=True,
            )

        scheduler.start()

        logger.info(
            "Scheduler iniciado (horário de Brasília). %s",
            "; ".join(f"{a.nome}: {a.descricao}" for a in AGENDA),
        )

    except Exception:
        logger.exception(
            "Erro ao iniciar o scheduler.",
        )
        raise


def parar_scheduler() -> None:
    """
    Encerra o scheduler.
    """

    if not scheduler.running:
        logger.info(
            "O scheduler já está parado.",
        )
        return

    try:
        scheduler.shutdown(
            wait=False,
        )

        logger.info(
            "Scheduler encerrado com sucesso.",
        )

    except Exception:
        logger.exception(
            "Erro ao encerrar o scheduler.",
        )
        raise
