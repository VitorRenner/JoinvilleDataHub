"""
Sobe o projeto inteiro com um comando:

    uv run python main.py

Atualiza o banco, compila o painel se ele mudou, liga o scheduler e a API e
mostra o link do site. Ctrl+C encerra tudo.
"""

import os
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import uvicorn

RAIZ = Path(__file__).resolve().parent
FRONT = RAIZ / "frontend"
PORTA = int(os.getenv("PORT", "8000"))
# Só esta máquina. HOST=0.0.0.0 abre para a rede, sem HTTPS: use com cuidado
HOST = os.getenv("HOST", "127.0.0.1")


def mostrar_link() -> None:
    print(
        "\n"
        "  ┌──────────────────────────────────────────────────┐\n"
        "    Joinville Data Hub no ar\n\n"
        f"    Site:     http://localhost:{PORTA}/painel\n"
        f"    Swagger:  http://localhost:{PORTA}/docs (depois de entrar)\n\n"
        "    Ctrl+C encerra a API e o scheduler\n"
        "  └──────────────────────────────────────────────────┘\n",
        flush=True,
    )


def porta_livre(host: str, porta: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        # Porta fechada há pouco (TIME_WAIT) conta como livre, igual ao uvicorn
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind((host, porta))
        except OSError:
            return False
    return True


def painel_desatualizado(front: Path = FRONT) -> bool:
    compilado = front / "dist" / "index.html"
    if not compilado.exists():
        return True
    fontes = [
        arquivo
        for pasta in ("src", "public")
        for arquivo in (front / pasta).rglob("*")
        if arquivo.is_file()
    ]
    fontes += [front / nome for nome in ("index.html", "package-lock.json")]
    momento = compilado.stat().st_mtime
    return any(f.exists() and f.stat().st_mtime > momento for f in fontes)


def compilar_painel() -> None:
    if not painel_desatualizado():
        return
    npm = shutil.which("npm")
    if npm is None:
        sys.exit("Falta o Node.js (npm) para compilar o painel.")
    if not (FRONT / "node_modules").is_dir():
        print("Instalando as dependências do painel…", flush=True)
        subprocess.run([npm, "ci"], cwd=FRONT, check=True)
    print("Compilando o painel…", flush=True)
    subprocess.run([npm, "run", "build"], cwd=FRONT, check=True)


def atualizar_banco() -> None:
    print("Atualizando o banco…", flush=True)
    resultado = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
    )
    if resultado.returncode != 0:
        # Só a última linha: o resto é rastro e pode ter o endereço do banco
        ultima = (resultado.stderr.strip().splitlines() or ["erro desconhecido"])[-1]
        sys.exit(
            "Não foi possível atualizar o banco. O PostgreSQL está ligado?\n"
            "  brew services run postgresql@17\n"
            f"Detalhe: {ultima[:200]}",
        )


class Servidor(uvicorn.Server):
    async def startup(self, sockets: list[socket.socket] | None = None) -> None:
        await super().startup(sockets)
        # Só depois de a porta estar aberta de verdade
        if self.started:
            mostrar_link()


def main() -> None:
    if not porta_livre(HOST, PORTA):
        sys.exit(
            f"A porta {PORTA} já está em uso. Se for o projeto já rodando: "
            f"http://localhost:{PORTA}/painel\n"
            "Senão, encerre o outro programa ou use outra porta: "
            "PORT=8001 uv run python main.py",
        )

    atualizar_banco()
    compilar_painel()

    scheduler = subprocess.Popen(
        [sys.executable, "-m", "src.scheduler.run"],
        cwd=RAIZ,
    )
    try:
        # Texto, e não o objeto: a API só é importada com o painel já compilado
        Servidor(uvicorn.Config("src.api.app:app", host=HOST, port=PORTA)).run()
    except KeyboardInterrupt:
        pass
    finally:
        scheduler.terminate()
        try:
            scheduler.wait(timeout=10)
        except subprocess.TimeoutExpired:
            scheduler.kill()


if __name__ == "__main__":
    main()
