"""Agenda das atualizações, usada pelo scheduler e pela rota /automacoes."""

from dataclasses import dataclass

from apscheduler.triggers.cron import CronTrigger  # type: ignore[import-untyped]

from src.core.settings import settings

FUSO = "America/Sao_Paulo"


@dataclass(frozen=True)
class Automacao:
    fonte: str
    nome: str
    modulo: str
    funcao: str
    hora: int
    # None = todo dia
    dia: int | None = None

    @property
    def gatilho(self) -> CronTrigger:
        return CronTrigger(day=self.dia, hour=self.hora, minute=0, timezone=FUSO)

    @property
    def descricao(self) -> str:
        quando = "Todo dia" if self.dia is None else f"Todo dia {self.dia} do mês"
        return f"{quando}, às {self.hora}h"


AGENDA = (
    Automacao(
        "caged",
        "CAGED",
        "src.services.atualizacao_caged",
        "atualizar_caged",
        hora=settings.SCHEDULER_CAGED_HORA,
    ),
    Automacao(
        "cempre",
        "CEMPRE",
        "src.services.atualizacao_cempre",
        "atualizar_cempre",
        dia=settings.SCHEDULER_CEMPRE_DIA,
        hora=settings.SCHEDULER_CEMPRE_HORA,
    ),
    Automacao(
        "rfb",
        "RFB",
        "src.services.atualizacao_rfb",
        "atualizar_rfb",
        dia=settings.SCHEDULER_RFB_DIA,
        hora=settings.SCHEDULER_RFB_HORA,
    ),
    Automacao(
        "ibge",
        "IBGE",
        "src.services.atualizacao_ibge",
        "atualizar_ibge",
        dia=settings.SCHEDULER_IBGE_DIA,
        hora=settings.SCHEDULER_IBGE_HORA,
    ),
)
