"""
Modelos do banco de dados, um arquivo por fonte de dados.

Este pacote reexporta todas as classes para manter compatíveis os imports
`from src.database.models import ...` e para registrar todas as tabelas
no Base.metadata (necessário para o Alembic e para o create_all).
"""

from src.database.models.api_token import ApiToken
from src.database.models.caged import CagedMovimentacao
from src.database.models.cempre import CempreEmprego
from src.database.models.execucao import ExecucaoEtl
from src.database.models.ibge import IbgeIndicador
from src.database.models.login import LoginCodigo, Sessao
from src.database.models.rfb import RfbEmpresa

__all__ = [
    "ApiToken",
    "CagedMovimentacao",
    "CempreEmprego",
    "ExecucaoEtl",
    "IbgeIndicador",
    "LoginCodigo",
    "RfbEmpresa",
    "Sessao",
]
