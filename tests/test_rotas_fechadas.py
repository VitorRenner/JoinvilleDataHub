import pytest

from src.api.app import app

pytestmark = pytest.mark.sem_sessao

ABERTAS = {"/", "/health"}
# Rotas sem sessão por natureza: são elas que criam ou encerram a sessão
LOGIN = {"/auth/codigo", "/auth/entrar", "/auth/sair"}


def _rotas():
    return [
        (metodo.upper(), caminho)
        for caminho, metodos in app.openapi()["paths"].items()
        for metodo in metodos
        if caminho not in ABERTAS | LOGIN
    ]


@pytest.mark.parametrize(("metodo", "caminho"), _rotas())
def test_toda_rota_exige_credencial(client, metodo, caminho):
    resp = client.request(metodo, caminho.replace("{registro_id}", "1"), json={})
    assert resp.status_code == 401


@pytest.mark.parametrize("caminho", ["/docs", "/openapi.json"])
def test_swagger_exige_login(client, caminho):
    assert client.get(caminho).status_code == 401


@pytest.mark.parametrize("caminho", sorted(ABERTAS))
def test_rotas_abertas(client, caminho):
    assert client.get(caminho).status_code == 200


def test_cabecalhos_de_seguranca(client):
    h = client.get("/health").headers
    assert "frame-ancestors 'none'" in h["content-security-policy"]
    assert "unsafe-inline" not in h["content-security-policy"]
    assert h["x-content-type-options"] == "nosniff"
    assert h["cache-control"] == "no-store"
