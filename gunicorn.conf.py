"""Lido automaticamente pelo gunicorn (Docker)."""

import os


def when_ready(_servidor: object) -> None:
    # Roda uma vez, no processo principal, e não em cada worker
    if url := os.getenv("URL_PAINEL"):
        print(f"\n  Joinville Data Hub no ar: {url}\n", flush=True)
