"""cria login_codigos, sessoes e execucoes_etl

Revision ID: d1a7c4e9b3f6
Revises: c9f1a3b5d7e2
Create Date: 2026-11-30 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd1a7c4e9b3f6'
down_revision: Union[str, Sequence[str], None] = 'c9f1a3b5d7e2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'login_codigos',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('email_hash', sa.String(length=64), nullable=False),
        sa.Column('ip_hash', sa.String(length=64), nullable=False),
        sa.Column('pedido_hash', sa.String(length=64), nullable=False),
        sa.Column('codigo_hash', sa.String(length=64), nullable=False),
        sa.Column('tentativas', sa.Integer(), nullable=False),
        sa.Column('criado_em', sa.BigInteger(), nullable=False),
        sa.Column('expira_em', sa.BigInteger(), nullable=False),
        sa.Column('usado_em', sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_login_codigos_email_hash'), 'login_codigos', ['email_hash'])
    op.create_index(op.f('ix_login_codigos_ip_hash'), 'login_codigos', ['ip_hash'])
    op.create_index(
        op.f('ix_login_codigos_pedido_hash'),
        'login_codigos',
        ['pedido_hash'],
        unique=True,
    )

    op.create_table(
        'sessoes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('token_hash', sa.String(length=64), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('criado_em', sa.BigInteger(), nullable=False),
        sa.Column('expira_em', sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_sessoes_token_hash'), 'sessoes', ['token_hash'], unique=True)

    op.create_table(
        'execucoes_etl',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('fonte', sa.String(length=20), nullable=False),
        sa.Column('situacao', sa.String(length=20), nullable=False),
        sa.Column('inicio', sa.BigInteger(), nullable=False),
        sa.Column('fim', sa.BigInteger(), nullable=True),
        sa.Column('registros', sa.Integer(), nullable=True),
        sa.Column('erro', sa.String(length=100), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_execucoes_etl_fonte'), 'execucoes_etl', ['fonte'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_execucoes_etl_fonte'), table_name='execucoes_etl')
    op.drop_table('execucoes_etl')
    op.drop_index(op.f('ix_sessoes_token_hash'), table_name='sessoes')
    op.drop_table('sessoes')
    op.drop_index(op.f('ix_login_codigos_pedido_hash'), table_name='login_codigos')
    op.drop_index(op.f('ix_login_codigos_ip_hash'), table_name='login_codigos')
    op.drop_index(op.f('ix_login_codigos_email_hash'), table_name='login_codigos')
    op.drop_table('login_codigos')
