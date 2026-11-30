import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from src.api.app import app
from src.api.routers import auth as rota_auth
from src.core import email as modulo_email
from src.core.sessao import COOKIE_PEDIDO, COOKIE_SESSAO
from src.core.settings import settings
from src.database import repositorio_login
from src.database.models import LoginCodigo, Sessao
from tests.conftest import TestingSessionLocal

pytestmark = pytest.mark.sem_sessao

EMAIL = "pessoa@exemplo.com"


@pytest.fixture
def db():
    sessao = TestingSessionLocal()
    yield sessao
    sessao.close()


@pytest.fixture
def cliente():
    # Um por teste: os cookies não passam de um teste para o outro
    with TestClient(app) as c:
        yield c


@pytest.fixture
def caixa(monkeypatch):
    """Guarda os emails que seriam enviados."""

    enviados = []
    monkeypatch.setattr(
        rota_auth,
        "enviar_codigo",
        lambda destino, codigo: enviados.append((destino, codigo)),
    )
    return enviados


def entrar(cliente, caixa, email=EMAIL):
    cliente.post("/auth/codigo", json={"email": email})
    return cliente.post(
        "/auth/entrar",
        json={"email": email, "codigo": caixa[-1][1]},
    )


def outro_codigo(codigo: str) -> str:
    return f"{(int(codigo) + 1) % 1_000_000:06d}"


def test_fluxo_completo(cliente, caixa):
    resp = entrar(cliente, caixa)

    assert resp.status_code == 200
    assert resp.json()["email"] == EMAIL
    assert cliente.get("/auth/eu").json()["email"] == EMAIL
    assert cliente.get("/caged/").status_code == 200


def test_cookie_protegido(cliente, caixa):
    cookie = entrar(cliente, caixa).headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/" in cookie


def test_cookies_de_producao(cliente, caixa, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "senha")

    seguro = TestClient(app, base_url="https://testserver")
    pedido = seguro.post("/auth/codigo", json={"email": EMAIL})
    sessao = seguro.post(
        "/auth/entrar",
        json={"email": EMAIL, "codigo": caixa[-1][1]},
    )

    for resposta, nome in ((pedido, "jdh_pedido"), (sessao, "jdh_sessao")):
        cookie = resposta.headers.get_list("set-cookie")[0]
        assert cookie.startswith(f"__Host-{nome}=")
        assert "Secure" in cookie
        assert "HttpOnly" in cookie
    assert seguro.get("/auth/eu").status_code == 200


def test_terceiro_nao_gasta_as_tentativas_de_outra_pessoa(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    certo = caixa[0][1]

    with TestClient(app) as terceiro:
        for _ in range(10):
            terceiro.post(
                "/auth/entrar",
                json={"email": EMAIL, "codigo": outro_codigo(certo)},
            )

    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": certo})
    assert resp.status_code == 200


def test_terceiro_nao_bloqueia_os_pedidos_de_outra_pessoa(db):
    for _ in range(repositorio_login.MAX_PEDIDOS_POR_EMAIL_E_IP):
        repositorio_login.criar_codigo(db, EMAIL, "6.6.6.6")
    with pytest.raises(repositorio_login.MuitosPedidos):
        repositorio_login.criar_codigo(db, EMAIL, "6.6.6.6")

    _, codigo = repositorio_login.criar_codigo(db, EMAIL, "1.1.1.1")
    assert len(codigo) == 6


def test_codigo_nao_serve_em_outro_navegador(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    cliente.cookies.delete(COOKIE_PEDIDO)
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": caixa[0][1]})
    assert resp.status_code == 401


def test_teto_por_email_vindo_de_muitos_ips(db):
    for i in range(repositorio_login.MAX_PEDIDOS_POR_EMAIL):
        repositorio_login.criar_codigo(db, EMAIL, f"10.0.0.{i}")
    with pytest.raises(repositorio_login.MuitosPedidos):
        repositorio_login.criar_codigo(db, EMAIL, "10.0.1.1")


def test_email_com_maiusculas_e_espacos(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": "Pessoa@Exemplo.com"})
    assert caixa[0][0] == EMAIL


def test_limite_por_ip(cliente, caixa):
    codigos = [
        cliente.post("/auth/codigo", json={"email": f"p{i}@exemplo.com"}).status_code
        for i in range(11)
    ]
    assert codigos[:10] == [202] * 10
    assert codigos[10] == 429


def test_limite_por_dia(cliente, caixa, db):
    for i in range(repositorio_login.MAX_PEDIDOS_POR_EMAIL_DIA):
        repositorio_login.criar_codigo(db, EMAIL, f"1.1.1.{i}")
        # Sai da janela de 15 min, mas continua dentro do dia
        db.execute(update(LoginCodigo).values(criado_em=int(time.time()) - 3600))
        db.commit()
    with pytest.raises(repositorio_login.MuitosPedidos):
        repositorio_login.criar_codigo(db, EMAIL, "1.1.1.1")


def test_codigo_errado(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    resp = cliente.post(
        "/auth/entrar",
        json={"email": EMAIL, "codigo": outro_codigo(caixa[0][1])},
    )
    assert resp.status_code == 401


def test_codigo_bloqueia_depois_de_5_erros(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    certo = caixa[0][1]
    for _ in range(5):
        cliente.post(
            "/auth/entrar",
            json={"email": EMAIL, "codigo": outro_codigo(certo)},
        )
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": certo})
    assert resp.status_code == 401


def test_codigo_so_serve_uma_vez(cliente, caixa):
    assert entrar(cliente, caixa).status_code == 200
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": caixa[0][1]})
    assert resp.status_code == 401


def test_codigo_vencido(cliente, caixa, db):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    db.execute(update(LoginCodigo).values(expira_em=int(time.time()) - 1))
    db.commit()
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": caixa[0][1]})
    assert resp.status_code == 401


def test_codigo_novo_anula_o_anterior(cliente, caixa):
    cliente.post("/auth/codigo", json={"email": EMAIL})
    cliente.post("/auth/codigo", json={"email": EMAIL})
    if caixa[0][1] == caixa[1][1]:
        pytest.skip("os dois códigos saíram iguais por acaso")
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": caixa[0][1]})
    assert resp.status_code == 401


def test_banco_nao_guarda_codigo_nem_token(cliente, caixa, db):
    entrar(cliente, caixa)
    pedido = db.scalars(select(LoginCodigo)).one()
    sessao = db.scalars(select(Sessao)).one()

    assert caixa[0][1] not in (pedido.codigo_hash, pedido.email_hash)
    assert EMAIL not in (pedido.email_hash, pedido.ip_hash)
    assert sessao.token_hash != cliente.cookies[COOKIE_SESSAO]


def test_sair_invalida_no_servidor(cliente, caixa):
    entrar(cliente, caixa)
    token = cliente.cookies[COOKIE_SESSAO]
    cliente.post("/auth/sair")
    cliente.cookies.set(COOKIE_SESSAO, token)
    assert cliente.get("/auth/eu").status_code == 401


def test_sessao_vencida(cliente, caixa, db):
    entrar(cliente, caixa)
    db.execute(update(Sessao).values(expira_em=int(time.time()) - 1))
    db.commit()
    assert cliente.get("/caged/").status_code == 401


def test_origem_de_outro_site_e_recusada(cliente, caixa):
    resp = cliente.post(
        "/auth/codigo",
        json={"email": EMAIL},
        headers={"Origin": "https://malicioso.exemplo"},
    )
    assert resp.status_code == 403
    assert caixa == []


def test_mesma_origem_e_aceita(cliente, caixa):
    resp = cliente.post(
        "/auth/codigo",
        json={"email": EMAIL},
        headers={"Origin": "http://testserver"},
    )
    assert resp.status_code == 202


@pytest.mark.parametrize(
    "email",
    [
        "",
        "sem-arroba",
        "a@b",
        "x" * 260 + "@e.com",
        "é@b.co",
        # Virariam mais de um destinatário ou um cabeçalho quebrado
        "a,b@c.co",
        "a;b@c.co",
        "<a@b.co>",
        "a@-b.co",
        "a@b.co\nBcc: c@d.co",
    ],
)
def test_email_invalido(cliente, email):
    assert cliente.post("/auth/codigo", json={"email": email}).status_code == 422


def test_email_com_caractere_invalido_nao_vira_500(cliente):
    resp = cliente.post(
        "/auth/codigo",
        content=b'{"email": "\\ud800@b.co"}',
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


def test_erro_de_validacao_nao_devolve_o_que_foi_enviado(cliente):
    resp = cliente.post("/auth/codigo", json={"email": "segredo-digitado"})
    assert resp.status_code == 422
    assert "segredo-digitado" not in resp.text


@pytest.mark.parametrize("codigo", ["12345", "1234567", "abcdef", "١٢٣٤٥٦"])
def test_codigo_mal_formado(cliente, codigo):
    resp = cliente.post("/auth/entrar", json={"email": EMAIL, "codigo": codigo})
    assert resp.status_code == 422


def test_login_desligado_sem_chave(cliente, monkeypatch):
    monkeypatch.setattr(settings, "SECRET_KEY", "curta")
    assert cliente.post("/auth/codigo", json={"email": EMAIL}).status_code == 503


@pytest.mark.parametrize(
    "email",
    [
        "aluno@univille.br",
        "pessoa@gmail.com",
        "pessoa@outlook.com",
        "pessoa@hotmail.com.br",
        "nome.sobrenome+teste@empresa.com.br",
    ],
)
def test_qualquer_email_permanente_entra(cliente, caixa, email):
    assert entrar(cliente, caixa, email).status_code == 200
    assert caixa[-1][0] == email
    assert cliente.get("/caged/").status_code == 200


@pytest.mark.parametrize(
    "email",
    ["x@mailinator.com", "x@YOPMAIL.com", "x@sub.mailinator.com"],
)
def test_email_descartavel_e_recusado(cliente, caixa, email):
    resp = cliente.post("/auth/codigo", json={"email": email})
    assert resp.status_code == 422
    assert "permanente" in resp.json()["detail"]
    assert caixa == []


def test_teto_diario_protege_a_conta_que_envia(db, monkeypatch):
    monkeypatch.setattr(repositorio_login, "MAX_PEDIDOS_DIA", 2)
    repositorio_login.criar_codigo(db, "a@exemplo.com", "1.1.1.1")
    repositorio_login.criar_codigo(db, "b@exemplo.com", "2.2.2.2")
    with pytest.raises(repositorio_login.MuitosPedidos):
        repositorio_login.criar_codigo(db, "c@exemplo.com", "3.3.3.3")


def test_sem_smtp_a_mensagem_aponta_para_o_terminal(cliente, caixa):
    resposta = cliente.post("/auth/codigo", json={"email": EMAIL}).json()
    assert "terminal" in resposta["mensagem"]


def test_email_enviado_tem_cabecalhos_de_entrega(monkeypatch):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "senha")
    enviados = []

    class Servidor:
        def __init__(self, *_a, **_k): ...
        def __enter__(self):
            return self

        def __exit__(self, *_a): ...
        def starttls(self, **_k): ...
        def login(self, *_a): ...
        def send_message(self, mensagem):
            enviados.append(mensagem)

    monkeypatch.setattr(modulo_email.smtplib, "SMTP", Servidor)
    modulo_email.enviar_codigo("aluno@univille.br", "123456")

    (mensagem,) = enviados
    assert mensagem["To"] == "aluno@univille.br"
    assert "remetente@exemplo.com" in mensagem["From"]
    assert mensagem["Date"] and mensagem["Message-ID"]
    assert "123456" in mensagem.get_content()


def test_com_smtp_a_mensagem_fala_do_email(cliente, caixa, monkeypatch):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "senha")
    resposta = cliente.post("/auth/codigo", json={"email": EMAIL}).json()
    assert "Código enviado" in resposta["mensagem"]


def test_producao_recusa_chave_de_exemplo(cliente, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "senha")
    monkeypatch.setattr(
        settings,
        "SECRET_KEY",
        "CHANGE_ME_GENERATE_WITH_OPENSSL_RAND_HEX_32",
    )
    resp = cliente.post("/auth/codigo", json={"email": EMAIL})
    assert resp.status_code == 503
    assert "SECRET_KEY" in resp.json()["detail"]


def test_producao_sem_smtp_recusa_o_login(cliente, monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    assert cliente.post("/auth/codigo", json={"email": EMAIL}).status_code == 503


def test_producao_nunca_mostra_o_codigo(monkeypatch, capsys):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    modulo_email.enviar_codigo(EMAIL, "123456")
    saida = capsys.readouterr()
    assert "123456" not in saida.out + saida.err


def test_falha_de_smtp_nao_vaza_email_nem_codigo(monkeypatch, caplog):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "remetente@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "senha")

    def falhar(*_a, **_k):
        raise OSError(f"falha ao entregar 123456 para {EMAIL}")

    monkeypatch.setattr(modulo_email.smtplib, "SMTP", falhar)
    modulo_email.enviar_codigo(EMAIL, "123456")

    assert "OSError" in caplog.text
    assert "123456" not in caplog.text
    assert EMAIL not in caplog.text
