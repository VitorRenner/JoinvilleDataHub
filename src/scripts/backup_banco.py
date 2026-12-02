"""
Backup dos dados públicos. As tabelas de login e tokens vão só com a estrutura,
sem nenhuma linha: o banco restaurado funciona, mas não leva emails nem códigos.

Precisa do pg_dump e, para --testar, do pg_restore.

Uso:
    uv run python -m src.scripts.backup_banco
    uv run python -m src.scripts.backup_banco --testar postgresql:///postgres
    uv run python -m src.scripts.backup_banco --enviar gs://meu-bucket/joinville
    uv run python -m src.scripts.backup_banco --enviar drive:joinville-data-hub-backup

--testar restaura num banco temporário do servidor informado, compara a
contagem de linhas e apaga o banco temporário. O usuário dessa URL precisa poder
criar bancos. --enviar usa o gcloud (gs://) ou o rclone (remoto:pasta, ex.: Google
Drive) já autenticados.
"""

import argparse
import hashlib
import os
import secrets
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url

from src.core.settings import settings

PASTA = Path("data/backups")

# Lista fechada: tabela nova só entra no backup se for incluída aqui
TABELAS = (
    "alembic_version",
    "caged_movimentacao",
    "cempre_emprego",
    "execucoes_etl",
    "ibge_indicadores",
    "rfb_empresas",
)
# Só a estrutura: dados pessoais e credenciais nunca entram no arquivo
SO_ESTRUTURA = ("api_tokens", "login_codigos", "sessoes")


def _ambiente(url: URL) -> dict[str, str]:
    """Credenciais por variável de ambiente: não aparecem na lista de processos."""

    opcoes = {nome: str(valor) for nome, valor in url.query.items()}
    valores = {
        "PGSSLMODE": opcoes.get("sslmode"),
        "PGSSLROOTCERT": opcoes.get("sslrootcert"),
        "PGHOST": url.host or opcoes.get("host"),
        "PGPORT": str(url.port) if url.port else None,
        "PGUSER": url.username,
        "PGPASSWORD": url.password,
        "PGDATABASE": url.database,
    }
    return os.environ | {nome: valor for nome, valor in valores.items() if valor}


def comando_dump(destino: Path) -> list[str]:
    tabelas = [f"--table=public.{tabela}" for tabela in TABELAS + SO_ESTRUTURA]
    vazias = [f"--exclude-table-data=public.{tabela}" for tabela in SO_ESTRUTURA]
    return [
        "pg_dump",
        # Tabela que não existe vira erro, e não um backup incompleto
        "--strict-names",
        "--format=custom",
        "--no-owner",
        "--no-privileges",
        f"--file={destino}",
        *tabelas,
        *vazias,
    ]


def sha256(arquivo: Path) -> str:
    with arquivo.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def gerar(url: URL, pasta: Path = PASTA) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    nome = datetime.now(UTC).strftime("joinville-%Y%m%dT%H%M%SZ.dump")
    parcial = pasta / f"{nome}.parcial"
    try:
        subprocess.run(comando_dump(parcial), env=_ambiente(url), check=True)
        # Só ganha o nome final depois de completo
        destino = parcial.rename(pasta / nome)
    finally:
        parcial.unlink(missing_ok=True)
    destino.with_suffix(".dump.sha256").write_text(f"{sha256(destino)}  {nome}\n")
    return destino


def contar(url: URL, tabelas: tuple[str, ...] = TABELAS) -> dict[str, int]:
    motor = create_engine(url)
    try:
        with motor.connect() as conexao:
            return {
                tabela: conexao.execute(
                    text(f"SELECT count(*) FROM {tabela}"),  # nomes fixos acima
                ).scalar_one()
                for tabela in tabelas
            }
    finally:
        motor.dispose()


def testar(arquivo: Path, origem: URL, servidor: URL) -> dict[str, int]:
    """Restaura num banco temporário e devolve as contagens conferidas."""

    nome = f"jdh_restauracao_{secrets.token_hex(4)}"
    temporario = servidor.set(database=nome)
    motor = create_engine(servidor, isolation_level="AUTOCOMMIT")
    criado = False
    try:
        with motor.connect() as conexao:
            conexao.execute(text(f"CREATE DATABASE {nome}"))
        criado = True
        subprocess.run(
            ["pg_restore", "--exit-on-error", "--no-owner", f"--dbname={nome}"]
            + [str(arquivo)],
            env=_ambiente(temporario),
            check=True,
        )
        esperado, obtido = contar(origem), contar(temporario)
        if esperado != obtido:
            raise RuntimeError(f"Restauração diferente: {esperado} x {obtido}")
        privadas = contar(temporario, SO_ESTRUTURA)
        if any(privadas.values()):
            raise RuntimeError(f"Dados pessoais no backup: {privadas}")
        return obtido
    finally:
        if criado:
            with motor.connect() as conexao:
                conexao.execute(text(f"DROP DATABASE {nome}"))
        motor.dispose()


def comando_envio(arquivo: Path, destino: str) -> list[str]:
    """gs://bucket/pasta (Cloud Storage) ou remoto:pasta do rclone (Google Drive)."""

    arquivos = [str(arquivo), f"{arquivo}.sha256"]
    if destino.startswith("gs://"):
        return ["gcloud", "storage", "cp", *arquivos, f"{destino.rstrip('/')}/"]
    remoto, separador, pasta = destino.partition(":")
    # URL (https://…) não é remoto do rclone
    nome_valido = remoto.replace("-", "").replace("_", "").isalnum()
    if separador and nome_valido and not pasta.startswith("//"):
        # copyto não serve para dois arquivos: copy com filtro por nome
        return [
            "rclone",
            "copy",
            str(arquivo.parent),
            destino,
            "--include",
            arquivo.name,
            "--include",
            f"{arquivo.name}.sha256",
        ]
    raise ValueError("O destino deve ser gs://bucket ou remoto:pasta do rclone")


def enviar(arquivo: Path, destino: str) -> None:
    comando = comando_envio(arquivo, destino)
    if shutil.which(comando[0]) is None:
        raise RuntimeError(f"{comando[0]} não instalado: backup ficou só local.")
    subprocess.run(comando, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Backup dos dados públicos.")
    parser.add_argument("--testar", metavar="URL", help="servidor para restaurar")
    parser.add_argument(
        "--enviar", metavar="DESTINO", help="gs://bucket ou remoto:pasta do rclone"
    )
    args = parser.parse_args()

    url = make_url(settings.DATABASE_URL)
    try:
        arquivo = gerar(url)
        print(f"Backup: {arquivo} ({arquivo.stat().st_size} bytes)")
        if args.testar:
            servidor = make_url(args.testar).set(drivername=url.drivername)
            print("Restauração conferida:", testar(arquivo, url, servidor))
        if args.enviar:
            enviar(arquivo, args.enviar)
            print(f"Enviado para {args.enviar}")
    except (RuntimeError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Falha no backup: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
