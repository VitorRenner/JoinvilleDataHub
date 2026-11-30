"""
Troca a senha do usuário postgres por uma aleatória e atualiza .env e .env.docker.

Ninguém digita nem vê a senha. Também troca a SECRET_KEY de exemplo. Roda só na
sua máquina, com seu usuário do sistema como superusuário do PostgreSQL local.

Uso:
    uv run python -m src.scripts.trocar_senha_banco
"""

import os
import re
import secrets
import sys
from pathlib import Path

import psycopg2  # type: ignore[import-untyped]
from psycopg2 import sql
from psycopg2.extensions import encrypt_password  # type: ignore[import-untyped]

USUARIO = "postgres"
ARQUIVOS = (Path(".env"), Path(".env.docker"))

# A senha vai até o ÚLTIMO @: uma senha antiga com @ também é reconhecida
_URL = re.compile(
    rf"^(DATABASE_URL=[^:\n]+://{USUARIO}:)[^\n]*(@[^@\n]+)$",
    re.MULTILINE,
)
_CHAVE_DE_EXEMPLO = re.compile(r"^SECRET_KEY=CHANGE_ME[^\n]*$", re.MULTILINE)


def novo_conteudo(texto: str, senha: str, chave: str) -> str:
    texto, trocas = _URL.subn(
        lambda m: f"{m.group(1)}{senha}{m.group(2)}",
        texto,
    )
    if trocas != 1:
        raise ValueError(f"esperava uma DATABASE_URL do usuário {USUARIO}")
    return _CHAVE_DE_EXEMPLO.sub(f"SECRET_KEY={chave}", texto)


def gravar(arquivo: Path, conteudo: str) -> None:
    """Grava num temporário só seu e troca de uma vez: nunca fica pela metade."""

    temporario = arquivo.with_name(f"{arquivo.name}.novo")
    descritor = os.open(temporario, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descritor, "w") as saida:
        saida.write(conteudo)
    temporario.replace(arquivo)


def main() -> int:
    senha = secrets.token_hex(24)
    chave = secrets.token_hex(32)

    try:
        # Confere todos os arquivos antes de mexer no banco
        novos = {
            arquivo: novo_conteudo(arquivo.read_text(), senha, chave)
            for arquivo in ARQUIVOS
            if arquivo.exists()
        }
        if not novos:
            raise ValueError("nenhum .env encontrado: rode na pasta do projeto")

        # Socket local, com o usuário do sistema
        conexao = psycopg2.connect(dbname="postgres")
        try:
            with conexao, conexao.cursor() as cursor:
                # Já vai cifrada: a senha em texto nunca chega ao servidor nem ao log
                cifrada = encrypt_password(senha, USUARIO, conexao, "scram-sha-256")
                cursor.execute(
                    sql.SQL("ALTER ROLE {} PASSWORD {}").format(
                        sql.Identifier(USUARIO),
                        sql.Literal(cifrada),
                    ),
                )
                for arquivo, conteudo in novos.items():
                    gravar(arquivo, conteudo)
        finally:
            conexao.close()
    except (ValueError, OSError, psycopg2.Error) as exc:
        print(f"Nada concluído: {exc}", file=sys.stderr)
        return 1

    print("Senha trocada no banco e em:", ", ".join(a.name for a in novos))
    print("Reinicie o projeto e atualize a conexão do IntelliJ.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
