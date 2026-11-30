from sqlalchemy import BigInteger, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.conexao import Base


class ExecucaoEtl(Base):
    """Uma execução de atualização automática (um job do scheduler)."""

    __tablename__ = "execucoes_etl"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    fonte: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    # executando, sucesso, erro ou interrompida
    situacao: Mapped[str] = mapped_column(String(20), nullable=False)
    inicio: Mapped[int] = mapped_column(BigInteger, nullable=False)
    fim: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    registros: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Só o tipo do erro: a mensagem pode conter endereço ou credencial
    erro: Mapped[str | None] = mapped_column(String(100), nullable=True)
