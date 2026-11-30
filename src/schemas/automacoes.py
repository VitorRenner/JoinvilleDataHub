from datetime import datetime

from pydantic import BaseModel


class ExecucaoResponse(BaseModel):
    situacao: str
    inicio: datetime
    fim: datetime | None
    registros: int | None
    erro: str | None


class AutomacaoResponse(BaseModel):
    fonte: str
    nome: str
    agenda: str
    proxima_execucao: datetime | None
    # None = nenhuma execução registrada ainda
    ultima_execucao: ExecucaoResponse | None
    ultimo_periodo: str | None
    dados_atualizados_em: datetime | None
