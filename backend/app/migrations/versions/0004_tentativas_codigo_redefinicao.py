"""Limitar tentativas do código de recuperação de senha."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_tentativas_codigo_redefinicao"
down_revision: str | None = "0003_redefinicao_senha"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "tokens_redefinicao_senha",
        sa.Column("tentativas", sa.Integer(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("tokens_redefinicao_senha", "tentativas")
