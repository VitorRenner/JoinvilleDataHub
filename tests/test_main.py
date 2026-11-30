import os
import socket

import main


def _painel(tmp_path, idade_fonte, idade_dist):
    (tmp_path / "src").mkdir()
    (tmp_path / "dist").mkdir()
    fonte = tmp_path / "src" / "App.tsx"
    dist = tmp_path / "dist" / "index.html"
    for arquivo, momento in ((fonte, idade_fonte), (dist, idade_dist)):
        arquivo.write_text("x")
        os.utime(arquivo, (momento, momento))
    return tmp_path


def test_link_aparece_no_terminal(capsys):
    main.mostrar_link()
    assert f"http://localhost:{main.PORTA}/painel" in capsys.readouterr().out


def test_compila_quando_nao_existe(tmp_path):
    assert main.painel_desatualizado(tmp_path)


def test_compila_quando_o_codigo_mudou(tmp_path):
    assert main.painel_desatualizado(_painel(tmp_path, 200, 100))


def test_nao_compila_a_toa(tmp_path):
    assert not main.painel_desatualizado(_painel(tmp_path, 100, 200))


def test_detecta_porta_em_uso():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        s.listen()
        porta = s.getsockname()[1]
        assert not main.porta_livre("127.0.0.1", porta)
    assert main.porta_livre("127.0.0.1", porta)
