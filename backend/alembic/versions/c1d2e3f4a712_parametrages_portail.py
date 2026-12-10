"""parametrages_portail

Versions des paramétrages métier modifiées depuis le portail (ADR-017).

Revision ID: c1d2e3f4a712
Revises: b7c8d9e0f611
Create Date: 2026-12-11 12:00:00.000000

"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "c1d2e3f4a712"
down_revision: str | None = "b7c8d9e0f611"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "parametrage_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("nom", sa.String(length=64), nullable=False),
        sa.Column("numero", sa.Integer(), nullable=False),
        sa.Column("contenu", postgresql.JSONB(), nullable=False),
        sa.Column("motif", sa.Text(), nullable=False),
        sa.Column(
            "auteur_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("utilisateurs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("retablit_numero", sa.Integer(), nullable=True),
        sa.Column(
            "date_creation",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("nom", "numero", name="uq_parametrage_nom_numero"),
    )
    op.create_index("ix_parametrage_versions_nom", "parametrage_versions", ["nom"])
    op.create_index(
        "ix_parametrage_versions_date_creation", "parametrage_versions", ["date_creation"]
    )


def downgrade() -> None:
    op.drop_index("ix_parametrage_versions_date_creation", table_name="parametrage_versions")
    op.drop_index("ix_parametrage_versions_nom", table_name="parametrage_versions")
    op.drop_table("parametrage_versions")
