import pytest
from sqlalchemy import select

from src.database.models import CagedMovimentacao, ExecucaoEtl
from src.scheduler import scheduler
from src.scheduler.agenda import AGENDA
from src.services import execucoes
from tests.conftest import TestingSessionLocal


@pytest.fixture(autouse=True)
def banco_de_teste(monkeypatch):
    monkeypatch.setattr(execucoes, "SessionLocal", TestingSessionLocal)


def _execucoes():
    with TestingSessionLocal() as db:
        return db.scalars(select(ExecucaoEtl).order_by(ExecucaoEtl.id)).all()


def test_registra_sucesso():
    execucoes.executar_registrando("caged", lambda: 42)
    (linha,) = _execucoes()
    assert (linha.situacao, linha.registros, linha.erro) == ("sucesso", 42, None)
    assert linha.fim is not None


def test_registra_erro_sem_guardar_a_mensagem():
    def falhar():
        raise ValueError("postgresql://usuario:senha@host")

    with pytest.raises(ValueError):
        execucoes.executar_registrando("rfb", falhar)
    (linha,) = _execucoes()
    assert (linha.situacao, linha.erro) == ("erro", "ValueError")


def test_fecha_execucao_interrompida():
    with TestingSessionLocal() as db:
        db.add(ExecucaoEtl(fonte="rfb", situacao="executando", inicio=1))
        db.add(ExecucaoEtl(fonte="caged", situacao="executando", inicio=1))
        db.commit()
    scheduler._fechar_execucoes_abertas()
    assert [linha.situacao for linha in _execucoes()] == ["interrompida"] * 2
    assert all(linha.fim for linha in _execucoes())


def test_banco_fora_nao_impede_a_atualizacao(monkeypatch):
    from sqlalchemy.exc import OperationalError

    def sem_banco():
        raise OperationalError("SELECT 1", {}, Exception("fora do ar"))

    monkeypatch.setattr(execucoes, "SessionLocal", sem_banco)
    chamadas = []
    execucoes.executar_registrando("ibge", lambda: chamadas.append(1) or 1)
    assert chamadas == [1]


@pytest.mark.parametrize("automacao", AGENDA, ids=lambda a: a.fonte)
def test_scheduler_chama_a_funcao_da_fonte(automacao, monkeypatch):
    import importlib

    modulo = importlib.import_module(automacao.modulo)
    monkeypatch.setattr(modulo, automacao.funcao, lambda: 7)
    scheduler._executar(automacao)
    (linha,) = _execucoes()
    assert (linha.fonte, linha.situacao, linha.registros) == (
        automacao.fonte,
        "sucesso",
        7,
    )


def test_erro_na_fonte_nao_derruba_o_scheduler(monkeypatch):
    import src.services.atualizacao_ibge as ibge

    def falhar():
        raise RuntimeError("SIDRA fora do ar")

    monkeypatch.setattr(ibge, "atualizar_ibge", falhar)
    scheduler._executar(next(a for a in AGENDA if a.fonte == "ibge"))
    assert _execucoes()[0].situacao == "erro"


def test_horarios_da_agenda():
    from datetime import datetime
    from zoneinfo import ZoneInfo

    fuso = ZoneInfo("America/Sao_Paulo")
    agora = datetime(2026, 11, 30, 12, 0, tzinfo=fuso)
    proximas = {
        a.fonte: a.gatilho.get_next_fire_time(None, agora).astimezone(fuso)
        for a in AGENDA
    }
    assert proximas == {
        "caged": datetime(2026, 12, 1, 2, tzinfo=fuso),
        "cempre": datetime(2026, 12, 1, 3, tzinfo=fuso),
        "rfb": datetime(2026, 12, 15, 4, tzinfo=fuso),
        "ibge": datetime(2026, 12, 1, 5, tzinfo=fuso),
    }


def test_rota_lista_as_quatro_automacoes(client):
    with TestingSessionLocal() as db:
        db.add(
            CagedMovimentacao(
                competencia="2026-09",
                setor="C",
                admissoes=1,
                demissoes=0,
                saldo=1,
            ),
        )
        db.commit()
    execucoes.executar_registrando("caged", lambda: 1)

    corpo = {a["fonte"]: a for a in client.get("/automacoes").json()}

    assert set(corpo) == {"caged", "cempre", "rfb", "ibge"}
    assert corpo["caged"]["ultimo_periodo"] == "2026-09"
    assert corpo["caged"]["ultima_execucao"]["situacao"] == "sucesso"
    assert corpo["caged"]["agenda"] == "Todo dia, às 2h"
    assert corpo["rfb"]["ultima_execucao"] is None
    assert corpo["rfb"]["proxima_execucao"] is not None
