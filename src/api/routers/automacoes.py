from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.database import repositorio_execucoes
from src.database.conexao import get_db
from src.database.models import ExecucaoEtl
from src.scheduler.agenda import AGENDA
from src.schemas.automacoes import AutomacaoResponse, ExecucaoResponse

router = APIRouter()


def _instante(epoch: int) -> datetime:
    return datetime.fromtimestamp(epoch, UTC)


def _execucao(execucao: ExecucaoEtl | None) -> ExecucaoResponse | None:
    if execucao is None:
        return None
    return ExecucaoResponse(
        situacao=execucao.situacao,
        inicio=_instante(execucao.inicio),
        fim=_instante(execucao.fim) if execucao.fim else None,
        registros=execucao.registros,
        erro=execucao.erro,
    )


@router.get(
    "",
    response_model=list[AutomacaoResponse],
    summary="Agenda e última execução de cada atualização automática",
)
def listar_automacoes(db: Session = Depends(get_db)) -> list[AutomacaoResponse]:
    agora = datetime.now(UTC)
    resposta = []
    for automacao in AGENDA:
        periodo, atualizado = repositorio_execucoes.situacao_dos_dados(
            db,
            automacao.fonte,
        )
        resposta.append(
            AutomacaoResponse(
                fonte=automacao.fonte,
                nome=automacao.nome,
                agenda=automacao.descricao,
                proxima_execucao=automacao.gatilho.get_next_fire_time(None, agora),
                ultima_execucao=_execucao(
                    repositorio_execucoes.ultima_execucao(db, automacao.fonte),
                ),
                ultimo_periodo=periodo,
                dados_atualizados_em=atualizado,
            ),
        )
    return resposta
