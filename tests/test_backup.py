import subprocess
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

from src.database.conexao import Base
from src.scripts import backup_banco

URL = make_url("postgresql+psycopg2://usuario:segredo@servidor:5433/banco")
PESSOAIS = {"api_tokens", "login_codigos", "sessoes"}


def test_toda_tabela_foi_classificada():
    """Tabela nova quebra aqui até alguém decidir se entra no backup."""

    assert set(Base.metadata.tables) == (
        set(backup_banco.TABELAS) - {"alembic_version"}
        | set(backup_banco.SO_ESTRUTURA)
    )


def test_dados_pessoais_ficam_fora():
    assert not PESSOAIS & set(backup_banco.TABELAS)
    comando = backup_banco.comando_dump(Path("x"))
    for tabela in PESSOAIS:
        # A estrutura vai (senão o login não existe no banco restaurado)...
        assert f"--table=public.{tabela}" in comando
        # ...mas nenhuma linha
        assert f"--exclude-table-data=public.{tabela}" in comando


def test_tabela_ausente_e_erro():
    assert "--strict-names" in backup_banco.comando_dump(Path("x"))


def test_opcoes_de_ssl_sao_mantidas():
    ambiente = backup_banco._ambiente(URL.set(query={"sslmode": "require"}))
    assert ambiente["PGSSLMODE"] == "require"


def test_senha_nao_vai_na_linha_de_comando():
    comando = " ".join(backup_banco.comando_dump(Path("x")))
    assert "segredo" not in comando
    assert backup_banco._ambiente(URL)["PGPASSWORD"] == "segredo"


def test_gera_arquivo_e_hash(tmp_path, monkeypatch):
    def pg_dump(comando, **_):
        destino = next(c for c in comando if c.startswith("--file="))
        Path(destino.removeprefix("--file=")).write_bytes(b"abc")

    monkeypatch.setattr(subprocess, "run", pg_dump)
    arquivo = backup_banco.gerar(URL, tmp_path)

    assert arquivo.read_bytes() == b"abc"
    assert Path(f"{arquivo}.sha256").read_text().startswith("ba7816bf")


def test_falha_no_dump_nao_deixa_arquivo(tmp_path, monkeypatch):
    def pg_dump(comando, **_):
        destino = next(c for c in comando if c.startswith("--file="))
        Path(destino.removeprefix("--file=")).write_bytes(b"metade")
        raise subprocess.CalledProcessError(1, "pg_dump")

    monkeypatch.setattr(subprocess, "run", pg_dump)
    with pytest.raises(subprocess.CalledProcessError):
        backup_banco.gerar(URL, tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_envio_sem_gcloud_falha_com_clareza(tmp_path, monkeypatch):
    monkeypatch.setattr(backup_banco.shutil, "which", lambda _: None)
    with pytest.raises(RuntimeError, match="gcloud"):
        backup_banco.enviar(tmp_path / "x.dump", "gs://bucket")


def test_envio_para_o_drive_usa_o_rclone(tmp_path):
    arquivo = tmp_path / "joinville-1.dump"
    comando = backup_banco.comando_envio(arquivo, "drive:joinville-data-hub-backup")
    destino = "drive:joinville-data-hub-backup"
    assert comando[:4] == ["rclone", "copy", str(tmp_path), destino]
    # Só o backup e o hash, nunca a pasta inteira
    assert comando[4:] == [
        "--include",
        "joinville-1.dump",
        "--include",
        "joinville-1.dump.sha256",
    ]


def test_envio_para_o_cloud_storage_usa_o_gcloud(tmp_path):
    comando = backup_banco.comando_envio(tmp_path / "x.dump", "gs://bucket/pasta/")
    assert comando[:3] == ["gcloud", "storage", "cp"]
    assert comando[-1] == "gs://bucket/pasta/"


@pytest.mark.parametrize("destino", ["/tmp/pasta", "https://exemplo.com", "pasta"])
def test_destino_desconhecido_e_recusado(tmp_path, destino):
    with pytest.raises(ValueError):
        backup_banco.comando_envio(tmp_path / "x.dump", destino)


def test_envio_sem_rclone_falha_com_clareza(tmp_path, monkeypatch):
    monkeypatch.setattr(backup_banco.shutil, "which", lambda _: None)
    with pytest.raises(RuntimeError, match="rclone"):
        backup_banco.enviar(tmp_path / "x.dump", "drive:pasta")
