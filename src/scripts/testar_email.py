"""
Envia um email de teste e explica o erro, se houver.

Uso:
    uv run python -m src.scripts.testar_email --para voce@univille.br
"""

import argparse
import smtplib
import sys

from src.core.email import envio_configurado, montar, transmitir
from src.core.settings import settings


def _explicar(exc: Exception) -> str:
    if isinstance(exc, smtplib.SMTPAuthenticationError):
        return (
            "o Gmail recusou o login. Confira SMTP_USUARIO e use a senha de app "
            "(16 letras), não a senha da conta."
        )
    if isinstance(exc, smtplib.SMTPRecipientsRefused):
        return "o destinatário foi recusado. Confira o endereço."
    if isinstance(exc, smtplib.SMTPException):
        return f"o servidor de email recusou o envio ({type(exc).__name__})."
    return f"sem contato com o servidor: rede ou porta ({type(exc).__name__})."


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Testa o envio de email.")
    parser.add_argument("--para", required=True)
    args = parser.parse_args(argumentos)

    if not envio_configurado():
        print("Faltam SMTP_USUARIO e SMTP_SENHA_APP no .env.", file=sys.stderr)
        return 1

    mensagem = montar(
        args.para,
        "Teste do Joinville Data Hub",
        "O envio de email do Joinville Data Hub está funcionando.\n",
    )
    try:
        transmitir(mensagem)
    except (OSError, smtplib.SMTPException) as exc:
        print(f"Falhou: {_explicar(exc)}", file=sys.stderr)
        return 1

    print(f"Email aceito por {settings.SMTP_HOST}. Confira a caixa e o spam.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
