import pytest

from src.core.settings import settings
from src.scripts import configurar_email as script


@pytest.fixture
def ambiente(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("A=1\nSMTP_USUARIO=\nSMTP_SENHA_APP=\nB=2\n")
    docker = tmp_path / ".env.docker"
    docker.write_text("A=1")
    monkeypatch.setattr(script, "ARQUIVOS", (env, docker))
    # Devolve os valores reais das settings no fim do teste
    monkeypatch.setattr(settings, "SMTP_USUARIO", "")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "")
    return env, docker


def _responder(monkeypatch, email, senha, resultado=0):
    respostas = iter([email, ""])
    monkeypatch.setattr("builtins.input", lambda _: next(respostas))
    monkeypatch.setattr(script.getpass, "getpass", lambda _: senha)
    chamadas = []
    monkeypatch.setattr(
        script.testar_email,
        "main",
        lambda argumentos: chamadas.append(argumentos) or resultado,
    )
    return chamadas


def test_grava_depois_do_teste(ambiente, monkeypatch, capsys):
    chamadas = _responder(monkeypatch, "eu@exemplo.com", "abcd efgh ijkl mnop")
    assert script.main([]) == 0

    env, docker = ambiente
    assert env.read_text() == (
        "A=1\nSMTP_USUARIO=eu@exemplo.com\nSMTP_SENHA_APP=abcdefghijklmnop\nB=2\n"
    )
    assert "SMTP_SENHA_APP=abcdefghijklmnop\n" in docker.read_text()
    assert chamadas == [["--para", "eu@exemplo.com"]]
    saida = capsys.readouterr()
    assert "abcdefghijklmnop" not in saida.out + saida.err


def test_enter_vazio_le_da_area_de_transferencia(ambiente, monkeypatch):
    _responder(monkeypatch, "eu@exemplo.com", "")
    monkeypatch.setattr(script, "area_de_transferencia", lambda: "abcd efgh ijkl mnop")
    assert script.main([]) == 0
    assert "SMTP_SENHA_APP=abcdefghijklmnop\n" in ambiente[0].read_text()


@pytest.mark.parametrize(
    "colado",
    [
        "abcd efgh ijkl mnop",
        # Marcas que o terminal acrescenta ao colar
        "\x1b[200~abcd efgh ijkl mnop\x1b[201~",
        # Espaço fixo e espaço de largura zero, comuns ao copiar de página
        "abcd\u00a0efgh\u200bijkl mnop\r\n",
    ],
)
def test_limpa_o_que_vem_junto_ao_colar(colado):
    assert script.limpar(colado) == "abcdefghijklmnop"


def test_diz_quantos_caracteres_chegaram_sem_mostrar(ambiente, monkeypatch, capsys):
    _responder(monkeypatch, "eu@exemplo.com", "SenhaNormal123@")
    script.main([])
    erro = capsys.readouterr().err
    assert "15 caracteres" in erro
    assert "SenhaNormal" not in erro


def test_falha_no_envio_nao_grava(ambiente, monkeypatch):
    _responder(monkeypatch, "eu@exemplo.com", "abcdefghijklmnop", resultado=1)
    assert script.main([]) == 1
    assert "SMTP_USUARIO=\n" in ambiente[0].read_text()


@pytest.mark.parametrize(
    ("email", "senha"),
    [("sem-arroba", "abcdefghijklmnop"), ("eu@exemplo.com", "SenhaNormal123@")],
)
def test_entrada_invalida_nem_tenta_enviar(ambiente, monkeypatch, email, senha):
    chamadas = _responder(monkeypatch, email, senha)
    assert script.main([]) == 1
    assert chamadas == []


def _copias(monkeypatch, *valores):
    fila = iter(valores)
    monkeypatch.setattr(script, "area_de_transferencia", lambda: next(fila))
    monkeypatch.setattr(script.time, "sleep", lambda _: None)
    limpezas = []
    monkeypatch.setattr(
        script.subprocess,
        "run",
        lambda comando, **_: limpezas.append(comando),
    )
    return limpezas


def test_esperar_reconhece_a_senha_sozinho(ambiente, monkeypatch, capsys):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "eu@exemplo.com")
    monkeypatch.setattr(settings, "SMTP_SENHA_APP", "velhavelhavelhaa")
    chamadas = _responder(monkeypatch, "", "")
    limpezas = _copias(
        monkeypatch,
        "uv run python -m src.scripts.configurar_email",
        # A senha já gravada não dispara nada
        "velhavelhavelhaa",
        "abcd efgh ijkl mnop",
    )

    assert script.main(["--esperar"]) == 0
    assert "SMTP_SENHA_APP=abcdefghijklmnop\n" in ambiente[0].read_text()
    assert len(chamadas) == 1
    assert limpezas == [["pbcopy"]]
    saida = capsys.readouterr()
    assert "abcdefghijklmnop" not in saida.out + saida.err


def test_esperar_continua_se_a_senha_for_recusada(ambiente, monkeypatch):
    monkeypatch.setattr(settings, "SMTP_USUARIO", "eu@exemplo.com")
    resultados = iter([1, 0])
    _responder(monkeypatch, "", "")
    monkeypatch.setattr(script.testar_email, "main", lambda _: next(resultados))
    _copias(monkeypatch, "a" * 16, "a" * 16, "b" * 16)

    assert script.main(["--esperar"]) == 0
    assert f"SMTP_SENHA_APP={'b' * 16}\n" in ambiente[0].read_text()
