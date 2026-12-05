"""token de acceso a los borradores de inscripción

Revision ID: 005_token_borrador
Revises: 004_cohorte_numero_unico
Create Date: 2026-12-05 10:00:00.000000

- borradores_inscripcion.token: el borrador se recupera con el enlace enviado
  por email y no solo con el correo. Los borradores existentes quedan sin token
  y reciben uno la próxima vez que se guarden.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005_token_borrador"
down_revision: Union[str, None] = "004_cohorte_numero_unico"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("borradores_inscripcion", sa.Column("token", sa.String(64), nullable=True))
    op.create_unique_constraint(
        "uq_borradores_inscripcion_token", "borradores_inscripcion", ["token"]
    )


def downgrade() -> None:
    op.drop_constraint("uq_borradores_inscripcion_token", "borradores_inscripcion", type_="unique")
    op.drop_column("borradores_inscripcion", "token")
