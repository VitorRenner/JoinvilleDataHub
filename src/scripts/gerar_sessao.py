"""
Emite uma sessão curta para o smoke test, sem passar pelo email.

Roda só no servidor (precisa do DATABASE_URL e da SECRET_KEY do .env). O email
só identifica a sessão. Não existe rota HTTP equivalente, de propósito.

Uso:
    SMOKE_SESSAO=$(uv run python -m src.scripts.gerar_sessao --email voce@gmail.com) \\
        uv run python -m src.scripts.smoke_api
"""

import argparse

from src.database.conexao import SessionLocal
from src.database.repositorio_login import criar_sessao


def main() -> None:
    parser = argparse.ArgumentParser(description="Emite uma sessão curta.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--minutos", type=int, default=10, choices=range(1, 61))
    args = parser.parse_args()

    db = SessionLocal()
    try:
        print(criar_sessao(db, args.email, args.minutos * 60))
    finally:
        db.close()


if __name__ == "__main__":
    main()
