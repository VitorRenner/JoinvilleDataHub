import pytest

from src.core.settings import settings
from src.scripts import preparar_nuvem as script

URL = (
    "postgresql://dono:segredo@ep-x-1-pooler.us-east-1.aws.neon.tech/neondb"
    "?sslmode=require&channel_binding=require"
)


@pytest.mark.parametrize("texto", [URL, f"psql '{URL}'", f"  {URL}\n"])
def test_reconhece_a_url_copiada(texto):
    url = script.url_copiada(texto)
    assert url.drivername == "postgresql+psycopg2"
    assert url.host == "ep-x-1.us-east-1.aws.neon.tech"
    assert url.password == "segredo"
    assert url.query["sslmode"] == "require"


@pytest.mark.parametrize(
    "texto",
    [
        "",
        "uv run python main.py",
        URL.replace("segredo", "************"),
        "postgresql://a:b@localhost:5432/caged_db",
    ],
)
def test_ignora_o_resto(texto):
    assert script.url_copiada(texto) is None


def test_segredos_de_producao(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "eu@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "abcdefghijklmnop")
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "chave")
    texto = script.conteudo_producao(script.url_copiada(URL))

    assert "segredo@" in texto
    # A chave da produção nunca é a da sua máquina
    assert settings.SECRET_KEY not in texto


def test_nao_publica_sem_email_configurado(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "")
    monkeypatch.setattr(settings, "SMTP_USUARIO", "")
    with pytest.raises(RuntimeError, match="SMTP_SENHA_APP"):
        script.conteudo_producao(script.url_copiada(URL))


def test_banco_com_tabelas_e_recusado(tmp_path):
    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import make_url

    url = make_url(f"sqlite:///{tmp_path}/x.db")
    with create_engine(url).begin() as c:
        c.execute(text("create table t (id int)"))
    # SQLite usa o esquema main; basta para provar a recusa
    original = script.inspect
    script.inspect = lambda motor: type(
        "I",
        (),
        {"get_table_names": lambda _s, schema=None: original(motor).get_table_names()},
    )()
    try:
        with pytest.raises(RuntimeError, match="já tem tabelas"):
            script.restaurar(url)
    finally:
        script.inspect = original
