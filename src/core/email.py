import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

from src.core.settings import settings

logger = logging.getLogger(__name__)


# Serviços de caixa temporária mais comuns. Não é uma lista completa: quem
# garante que a pessoa é dona do email é o código enviado.
DOMINIOS_DESCARTAVEIS = frozenset(
    {
        "10minutemail.com",
        "dispostable.com",
        "emailondeck.com",
        "fakeinbox.com",
        "getnada.com",
        "guerrillamail.com",
        "mail.tm",
        "maildrop.cc",
        "mailinator.com",
        "mailnesia.com",
        "mintemail.com",
        "moakt.com",
        "mohmal.com",
        "sharklasers.com",
        "temp-mail.org",
        "tempail.com",
        "tempmail.com",
        "throwawaymail.com",
        "trashmail.com",
        "yopmail.com",
    },
)


def email_descartavel(email: str) -> bool:
    dominio = email.rpartition("@")[2].lower()
    return any(
        dominio == bloqueado or dominio.endswith(f".{bloqueado}")
        for bloqueado in DOMINIOS_DESCARTAVEIS
    )


def envio_configurado() -> bool:
    return bool(settings.SMTP_USUARIO and settings.SMTP_SENHA_APP)


def montar(destino: str, assunto: str, texto: str) -> EmailMessage:
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = formataddr(("Joinville Data Hub", settings.SMTP_USUARIO))
    mensagem["To"] = destino
    # Sem Date e Message-ID, Outlook e servidores de universidade tendem a
    # tratar a mensagem como spam
    mensagem["Date"] = formatdate(localtime=True)
    mensagem["Message-ID"] = make_msgid(
        domain=settings.SMTP_USUARIO.rpartition("@")[2],
    )
    mensagem.set_content(texto)
    return mensagem


def transmitir(mensagem: EmailMessage) -> None:
    with smtplib.SMTP(
        settings.SMTP_HOST,
        settings.SMTP_PORT,
        timeout=15,
    ) as servidor:
        servidor.starttls(context=ssl.create_default_context())
        servidor.login(settings.SMTP_USUARIO, settings.SMTP_SENHA_APP)
        servidor.send_message(mensagem)


def enviar_codigo(destino: str, codigo: str) -> None:
    """
    Envia o código de acesso. Roda depois da resposta (BackgroundTasks),
    então erro de envio só aparece no log, sem email nem código.
    """

    if not envio_configurado():
        if settings.em_desenvolvimento:
            # print, e não logger: não vai para o log estruturado
            print(f"[desenvolvimento] código de acesso: {codigo}", flush=True)
            return
        logger.error("Envio de email não configurado: código não enviado.")
        return

    mensagem = montar(
        destino,
        "Seu código de acesso ao Joinville Data Hub",
        f"Seu código de acesso é {codigo}.\n\n"
        "Ele vale por 10 minutos e só pode ser usado uma vez.\n"
        "Se você não pediu este código, ignore este email.\n",
    )

    try:
        transmitir(mensagem)
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Falha ao enviar o código de acesso: %s.", type(exc).__name__)
