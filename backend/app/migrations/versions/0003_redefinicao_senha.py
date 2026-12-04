"""Adicionar tokens de redefinição de senha."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_redefinicao_senha"
down_revision: str | None = "0002_mechanics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tokens_redefinicao_senha",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "usuario_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("hash_token", sa.String(length=64), nullable=False),
        sa.Column("expira_em", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_em", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "criado_em",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("hash_token", name="uq_tokens_redefinicao_senha_hash"),
    )
    op.create_index(
        "ix_tokens_redefinicao_senha_usuario_id",
        "tokens_redefinicao_senha",
        ["usuario_id"],
    )
    op.create_index(
        "ix_tokens_redefinicao_senha_expira_em",
        "tokens_redefinicao_senha",
        ["expira_em"],
    )


def downgrade() -> None:
    op.drop_index("ix_tokens_redefinicao_senha_expira_em", table_name="tokens_redefinicao_senha")
    op.drop_index("ix_tokens_redefinicao_senha_usuario_id", table_name="tokens_redefinicao_senha")
    op.drop_table("tokens_redefinicao_senha")
