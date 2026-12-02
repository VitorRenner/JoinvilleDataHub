import pytest

from src.scheduler import executar


@pytest.fixture
def registro(monkeypatch):
    chamadas = []

    def falso(fonte, atualizar):
        chamadas.append(fonte)
        atualizar()

    monkeypatch.setattr("src.services.execucoes.executar_registrando", falso)
    return chamadas


def test_roda_a_fonte_pedida(monkeypatch, registro):
    monkeypatch.setattr(
        "src.services.atualizacao_ibge.atualizar_ibge", lambda: 3, raising=True
    )
    assert executar.main(["ibge"]) == 0
    assert registro == ["ibge"]


def test_falha_vira_saida_1(monkeypatch, registro):
    def quebra():
        raise RuntimeError("fonte fora do ar")

    monkeypatch.setattr("src.services.atualizacao_ibge.atualizar_ibge", quebra)
    assert executar.main(["ibge"]) == 1


def test_fonte_desconhecida_e_recusada():
    with pytest.raises(SystemExit):
        executar.main(["nada"])
