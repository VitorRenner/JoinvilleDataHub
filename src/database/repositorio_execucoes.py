from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.database.models import (
    CagedMovimentacao,
    CempreEmprego,
    ExecucaoEtl,
    IbgeIndicador,
    RfbEmpresa,
)

_PERIODO = {
    "caged": CagedMovimentacao.competencia,
    "cempre": CempreEmprego.ano,
    "rfb": RfbEmpresa.competencia,
    "ibge": IbgeIndicador.ano,
}


def ultima_execucao(db: Session, fonte: str) -> ExecucaoEtl | None:
    return db.scalar(
        select(ExecucaoEtl)
        .where(ExecucaoEtl.fonte == fonte)
        .order_by(ExecucaoEtl.id.desc())
        .limit(1),
    )


def situacao_dos_dados(db: Session, fonte: str) -> tuple[str | None, datetime | None]:
    """Último período e momento da última gravação da fonte."""

    periodo = _PERIODO[fonte]
    linha = db.execute(
        select(func.max(periodo), func.max(periodo.class_.atualizado_em)),
    ).one()
    return linha[0], linha[1]
