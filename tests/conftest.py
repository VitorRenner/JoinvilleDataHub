import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configura banco de dados SQLite em memória para testes
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["ENVIRONMENT"] = "test"
os.environ["LOG_LEVEL"] = "DEBUG"
# Valores só de teste: os testes nunca usam a chave nem o email do .env real
os.environ["SECRET_KEY"] = "chave-so-de-teste-com-mais-de-32-caracteres"
os.environ["SMTP_USUARIO"] = ""
os.environ["SMTP_SENHA_APP"] = ""

from src.api.app import app
from src.core.sessao import (
    SessaoAtiva,
    exigir_sessao,
    exigir_sessao_na_leitura,
)
from src.database import models  # noqa: F401 ensure models are imported
from src.database.conexao import Base, get_db

engine_test = create_engine(
    "sqlite:///./test.db",
    connect_args={"check_same_thread": False},
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)

Base.metadata.create_all(bind=engine_test)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def sessao_de_teste(request):
    """
    Os testes das rotas rodam como alguém conectado. Os de login usam o
    marcador sem_sessao para passar pela verificação real.
    """

    if request.node.get_closest_marker("sem_sessao"):
        yield
        return

    app.dependency_overrides[exigir_sessao] = lambda: SessaoAtiva(
        email="pessoa@exemplo.com",
        expira_em=0,
    )
    app.dependency_overrides[exigir_sessao_na_leitura] = lambda: None
    yield
    app.dependency_overrides.pop(exigir_sessao)
    app.dependency_overrides.pop(exigir_sessao_na_leitura)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def clean_db():
    # limpa tabelas antes de cada teste
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)
    yield
    Base.metadata.drop_all(bind=engine_test)