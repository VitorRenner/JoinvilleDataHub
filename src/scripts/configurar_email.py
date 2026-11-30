"""
Configura o Gmail que envia os códigos: testa o envio e só então grava nos .env.

A senha nunca aparece na tela. Com --esperar, basta copiar a senha de app no
Google: o script reconhece as 16 letras na área de transferência sozinho.

Uso:
    uv run python -m src.scripts.configurar_email
    uv run python -m src.scripts.configurar_email --esperar
"""

import argparse
import getpass
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from pathlib import Path

from src.core.settings import settings
from src.scripts import testar_email
from src.scripts.trocar_senha_banco import gravar

ARQUIVOS = (Path(".env"), Path(".env.docker"))

_EMAIL = re.compile(r"[A-Za-z0-9.+_-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
_SENHA_DE_APP = re.compile(r"[a-z]{16}")


def limpar(colado: str) -> str:
    """Tira espaços, caracteres invisíveis e as marcas de colagem do terminal."""

    sem_marcas = re.sub(r"\x1b\[[0-9;]*[~A-Za-z]", "", colado)
    return "".join(
        c
        for c in sem_marcas
        if not c.isspace() and unicodedata.category(c) not in ("Cc", "Cf")
    )


def area_de_transferencia() -> str:
    if shutil.which("pbpaste") is None:
        return ""
    return subprocess.run(["pbpaste"], capture_output=True, text=True).stdout


def testar_e_gravar(usuario: str, senha: str, destino: str) -> bool:
    settings.SMTP_USUARIO = usuario
    settings.SMTP_SENHA_APP = senha
    if testar_email.main(["--para", destino]) != 0:
        print("Nada foi gravado.", file=sys.stderr)
        return False

    for arquivo in ARQUIVOS:
        if arquivo.exists():
            texto = definir(arquivo.read_text(), "SMTP_USUARIO", usuario)
            gravar(arquivo, definir(texto, "SMTP_SENHA_APP", senha))

    print("Gravado nos .env. Reinicie o projeto: uv run python main.py")
    return True


def esperar_copia(usuario: str, limite_segundos: int = 1800) -> int:
    """Vigia a área de transferência até uma senha de app nova funcionar."""

    print(f"Remetente: {usuario}")
    print("Esperando você copiar a senha de app no Google.")

    # A senha já gravada não conta: só uma nova
    tentadas = {settings.SMTP_SENHA_APP}
    fim = time.monotonic() + limite_segundos
    while time.monotonic() < fim:
        senha = limpar(area_de_transferencia())
        if _SENHA_DE_APP.fullmatch(senha) and senha not in tentadas:
            tentadas.add(senha)
            print("Senha reconhecida. Testando…", flush=True)
            if testar_e_gravar(usuario, senha, usuario):
                # Tira a senha da área de transferência
                subprocess.run(["pbcopy"], input="", text=True, check=False)
                return 0
            print("Continuo esperando outra senha.", flush=True)
        time.sleep(1)

    print("Tempo esgotado.", file=sys.stderr)
    return 1


def definir(texto: str, nome: str, valor: str) -> str:
    """Troca a linha da variável ou acrescenta no fim."""

    linha = f"{nome}={valor}"
    novo, trocas = re.subn(
        rf"^{nome}=[^\n]*$",
        lambda _: linha,
        texto,
        flags=re.MULTILINE,
    )
    return novo if trocas else f"{texto.rstrip()}\n{linha}\n"


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Configura o envio de email.")
    parser.add_argument("--esperar", action="store_true")
    args = parser.parse_args(argumentos)

    if args.esperar and settings.SMTP_USUARIO:
        return esperar_copia(settings.SMTP_USUARIO)

    usuario = input("Gmail que vai enviar os códigos: ").strip()
    if not _EMAIL.fullmatch(usuario):
        print("Isso não é um email.", file=sys.stderr)
        return 1

    if args.esperar:
        return esperar_copia(usuario)

    print("Copie a senha de app no Google e volte aqui.")
    digitado = getpass.getpass("Aperte só Enter para usar a senha copiada: ")
    senha = limpar(digitado or area_de_transferencia())
    if not _SENHA_DE_APP.fullmatch(senha):
        print(
            f"Chegaram {len(senha)} caracteres, e a senha de app tem 16 letras "
            "minúsculas. Copie de novo em https://myaccount.google.com/apppasswords "
            "(a senha normal do Gmail não serve).",
            file=sys.stderr,
        )
        return 1

    destino = input(f"Enviar o teste para (Enter = {usuario}): ").strip() or usuario

    return 0 if testar_e_gravar(usuario, senha, destino) else 1


if __name__ == "__main__":
    sys.exit(main())
