import pytest
from starlette.requests import Request

from src.core.rede import ip_do_cliente


def _pedido(cabecalho=None):
    cabecalhos = [(b"x-forwarded-for", cabecalho.encode())] if cabecalho else []
    return Request(
        {"type": "http", "headers": cabecalhos, "client": ("10.0.0.1", 1)},
    )


@pytest.mark.parametrize(
    ("cabecalho", "esperado"),
    [
        ("9.9.9.9", "9.9.9.9"),
        # O cliente inventou o primeiro; vale o que o proxy acrescentou
        ("1.1.1.1, 9.9.9.9", "9.9.9.9"),
        (None, "10.0.0.1"),
    ],
)
def test_no_cloud_run_vale_o_ultimo_ip(monkeypatch, cabecalho, esperado):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.setenv("K_SERVICE", "joinville-data-hub")
    assert ip_do_cliente(_pedido(cabecalho)) == esperado


def test_fora_do_cloud_run_o_cabecalho_e_ignorado(monkeypatch):
    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("K_SERVICE", raising=False)
    assert ip_do_cliente(_pedido("9.9.9.9")) == "10.0.0.1"


def _pedido_vercel(cabecalho=None):
    cabecalhos = [(b"x-vercel-forwarded-for", cabecalho.encode())] if cabecalho else []
    # O X-Forwarded-For escrito pelo cliente não pode ser usado na Vercel
    cabecalhos.append((b"x-forwarded-for", b"6.6.6.6"))
    return Request(
        {"type": "http", "headers": cabecalhos, "client": ("10.0.0.1", 1)},
    )


@pytest.mark.parametrize(
    ("cabecalho", "esperado"),
    [("9.9.9.9", "9.9.9.9"), (None, "10.0.0.1")],
)
def test_na_vercel_vale_o_cabecalho_da_plataforma(monkeypatch, cabecalho, esperado):
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.delenv("K_SERVICE", raising=False)
    assert ip_do_cliente(_pedido_vercel(cabecalho)) == esperado
