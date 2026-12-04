"""Add mechanic roster and work order assignment."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_mechanics"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mechanics",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "user_id",
            sa.Integer(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.UniqueConstraint("user_id", "name", name="uq_mechanics_user_id_name"),
    )
    op.create_index("ix_mechanics_user_id", "mechanics", ["user_id"])
    op.add_column(
        "work_orders",
        sa.Column("mechanic_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_work_orders_mechanic_id_mechanics",
        "work_orders",
        "mechanics",
        ["mechanic_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_work_orders_mechanic_id", "work_orders", ["mechanic_id"])


def downgrade() -> None:
    op.drop_index("ix_work_orders_mechanic_id", table_name="work_orders")
    op.drop_constraint(
        "fk_work_orders_mechanic_id_mechanics",
        "work_orders",
        type_="foreignkey",
    )
    op.drop_column("work_orders", "mechanic_id")
    op.drop_index("ix_mechanics_user_id", table_name="mechanics")
    op.drop_table("mechanics")
