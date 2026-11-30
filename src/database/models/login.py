from sqlalchemy import BigInteger, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from src.database.conexao import Base


class LoginCodigo(Base):
    """Pedido de código de acesso; guarda só hashes."""

    __tablename__ = "login_codigos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    # Cookie do navegador que pediu: só ele pode usar ou gastar este código
    pedido_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
    )
    codigo_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    tentativas: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    criado_em: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expira_em: Mapped[int] = mapped_column(BigInteger, nullable=False)
    usado_em: Mapped[int | None] = mapped_column(BigInteger, nullable=True)


class Sessao(Base):
    __tablename__ = "sessoes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        index=True,
    )
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    criado_em: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expira_em: Mapped[int] = mapped_column(BigInteger, nullable=False)
