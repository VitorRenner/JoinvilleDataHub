"""
Leva os dados para o PostgreSQL da nuvem (Neon) e gera o .env.producao.

Espera você copiar a URL de conexão no site do Neon: reconhece sozinho, restaura
um backup novo, confere as contagens e só então grava. Nada é apagado aqui, e um
banco que já tenha tabelas é recusado.

Uso:
    uv run python -m src.scripts.preparar_nuvem
"""

import re
import secrets
import subprocess
import sys
import time
from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import SQLAlchemyError

from src.core.settings import settings
from src.scripts import backup_banco
from src.scripts.configurar_email import area_de_transferencia
from src.scripts.trocar_senha_banco import gravar

ARQUIVO = Path(".env.producao")

_URL_NEON = re.compile(r"postgres(?:ql)?://[^\s'\"]+\.neon\.tech/[^\s'\"]+")


def url_copiada(texto: str) -> URL | None:
    """Aceita a URL pura ou o comando psql '...' que o Neon também oferece."""

    achado = _URL_NEON.search(texto)
    if achado is None:
        return None
    url = make_url(achado.group())
    if not url.password or "*" in url.password:
        # O Neon mostra asteriscos até você clicar em "Show password"
        return None
    # A conexão direta (sem -pooler) aceita a restauração inteira
    host = (url.host or "").replace("-pooler.", ".")
    return url.set(
        drivername="postgresql+psycopg2",
        host=host,
        query={"sslmode": "require"},
    )


def restaurar(destino: URL) -> dict[str, int]:
    origem = make_url(settings.DATABASE_URL)
    motor = create_engine(destino, hide_parameters=True)
    try:
        existentes = inspect(motor).get_table_names(schema="public")
    finally:
        motor.dispose()
    if existentes:
        raise RuntimeError("o banco da nuvem já tem tabelas: nada foi alterado")

    arquivo = backup_banco.gerar(origem)
    subprocess.run(
        [
            "pg_restore",
            "--exit-on-error",
            "--single-transaction",
            "--no-owner",
            "--no-privileges",
            f"--dbname={destino.database}",
            str(arquivo),
        ],
        env=backup_banco._ambiente(destino),
        check=True,
    )

    esperado, obtido = backup_banco.contar(origem), backup_banco.contar(destino)
    if esperado != obtido:
        raise RuntimeError(f"contagens diferentes: {esperado} x {obtido}")
    return obtido


def conteudo_producao(destino: URL) -> str:
    """Variáveis secretas do Cloud Run. A SECRET_KEY é nova, só da produção."""

    valores = {
        "DATABASE_URL": destino.render_as_string(hide_password=False),
        "SECRET_KEY": secrets.token_hex(32),
        "SMTP_SENHA_APP": settings.SMTP_SENHA_APP,
        "GEMINI_API_KEY": settings.GEMINI_API_KEY,
        "SMTP_USUARIO": settings.SMTP_USUARIO,
    }
    vazias = [nome for nome, valor in valores.items() if not valor]
    if vazias:
        raise RuntimeError(f"faltam no .env: {', '.join(vazias)}")
    return "".join(f"{nome}={valor}\n" for nome, valor in valores.items())


def main(limite_segundos: int = 1800) -> int:
    if ARQUIVO.exists():
        print(f"{ARQUIVO} já existe: o banco da nuvem já foi preparado.")
        return 0

    print("Esperando você copiar a URL de conexão no site do Neon.", flush=True)
    recusadas: set[str] = set()
    fim = time.monotonic() + limite_segundos
    while time.monotonic() < fim:
        destino = url_copiada(area_de_transferencia())
        if destino is not None and str(destino) not in recusadas:
            print("URL reconhecida. Restaurando os dados…", flush=True)
            try:
                contagens = restaurar(destino)
                gravar(ARQUIVO, conteudo_producao(destino))
            except (
                RuntimeError,
                OSError,
                SQLAlchemyError,
                subprocess.CalledProcessError,
            ) as exc:
                # Só o tipo em erro de banco: a mensagem pode ter o endereço
                detalhe = exc if isinstance(exc, RuntimeError) else type(exc).__name__
                print(f"Falhou: {detalhe}", file=sys.stderr)
                return 1
            subprocess.run(["pbcopy"], input="", text=True, check=False)
            print("Dados conferidos na nuvem:", contagens)
            print(f"Segredos gravados em {ARQUIVO} (fora do Git).")
            return 0
        time.sleep(1)

    print("Tempo esgotado.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
