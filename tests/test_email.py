import smtplib

import pytest

from src.core import email as modulo
from src.core.settings import Settings, settings
from src.scripts import testar_email


@pytest.fixture
def smtp(monkeypatch):
    """Servidor SMTP falso: registra o envio e pode falhar no login."""

    class Falso:
        enviados: list = []
        erro: Exception | None = None

        def __init__(self, *_a, **_k): ...
        def __enter__(self):
            return self

        def __exit__(self, *_a): ...
        def starttls(self, **_k): ...
        def login(self, *_a):
            if Falso.erro:
                raise Falso.erro

        def send_message(self, mensagem):
            Falso.enviados.append(mensagem)

    monkeypatch.setattr(modulo.smtplib, "SMTP", Falso)
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "abcdefghijklmnop")
    return Falso


def test_senha_de_app_colada_com_espacos(monkeypatch):
    monkeypatch.setenv("SMTP_SENHA_APP", "abcd efgh ijkl mnop")
    assert Settings().SMTP_SENHA_APP == "abcdefghijklmnop"


def test_teste_de_envio_funciona(smtp, capsys):
    assert testar_email.main(["--para", "pessoa@exemplo.com"]) == 0
    assert smtp.enviados[0]["To"] == "pessoa@exemplo.com"
    assert "aceito" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("erro", "trecho"),
    [
        (smtplib.SMTPAuthenticationError(535, b"segredo"), "senha de app"),
        (smtplib.SMTPRecipientsRefused({}), "destinatário"),
        (TimeoutError(), "rede"),
    ],
)
def test_teste_de_envio_explica_a_falha(smtp, capsys, erro, trecho):
    smtp.erro = erro
    assert testar_email.main(["--para", "pessoa@exemplo.com"]) == 1
    saida = capsys.readouterr()
    assert trecho in saida.err
    assert "segredo" not in saida.err


def test_teste_de_envio_sem_configuracao(monkeypatch, capsys):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "")
    assert testar_email.main(["--para", "pessoa@exemplo.com"]) == 1
    assert "SMTP_USUARIO" in capsys.readouterr().err
