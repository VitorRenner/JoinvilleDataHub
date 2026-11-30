import pytest
from sqlalchemy.engine import make_url

from src.scripts.trocar_senha_banco import gravar, novo_conteudo

NOVA = "a" * 48


@pytest.mark.parametrize("antiga", ["simples", "com@arroba@", "com:dois", ""])
@pytest.mark.parametrize("host", ["localhost", "host.docker.internal"])
def test_troca_so_a_senha(antiga, host):
    linha = f"DATABASE_URL=postgresql+psycopg2://postgres:{antiga}@{host}:5432/caged_db"
    texto = novo_conteudo(f"A=1\n{linha}\nB=x@y\n", NOVA, "chave")

    url = make_url(texto.splitlines()[1].removeprefix("DATABASE_URL="))
    assert (url.password, url.host, url.database) == (NOVA, host, "caged_db")
    assert texto.startswith("A=1\n") and texto.endswith("\nB=x@y\n")


def test_troca_a_chave_de_exemplo_e_mantem_a_real():
    base = "DATABASE_URL=postgresql://postgres:x@h:5432/b\nSECRET_KEY="
    assert "SECRET_KEY=nova" in novo_conteudo(base + "CHANGE_ME_X", NOVA, "nova")
    assert "SECRET_KEY=real" in novo_conteudo(base + "real", NOVA, "nova")


def test_sem_url_nao_altera_nada():
    with pytest.raises(ValueError):
        novo_conteudo("A=1\n", NOVA, "chave")


def test_arquivo_fica_legivel_so_pelo_dono(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text("velho")
    gravar(arquivo, "novo")
    assert arquivo.read_text() == "novo"
    assert arquivo.stat().st_mode & 0o777 == 0o600
    assert list(tmp_path.iterdir()) == [arquivo]
