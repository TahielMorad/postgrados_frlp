"""rol ALUMNO, entregas del trabajo final y baja del rol ADMIN

Revision ID: 003_rol_alumno
Revises: 002_esquema_completo
Create Date: 2026-11-29 10:00:00.000000

- usuarios: vínculo con el legajo del alumno y marca de contraseña provisoria.
- entregas_trabajo_final: versiones que sube el alumno y la corrección del CPR.
- Se eliminan los usuarios con rol ADMIN (rol fuera del SRS).
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_rol_alumno"
down_revision: Union[str, None] = "002_esquema_completo"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("usuarios", sa.Column("legajo_id", sa.String(36), nullable=True))
    op.create_foreign_key("fk_usuarios_legajo_id", "usuarios", "legajos", ["legajo_id"], ["id"])
    op.create_unique_constraint("uq_usuarios_legajo_id", "usuarios", ["legajo_id"])
    op.add_column(
        "usuarios",
        sa.Column("debe_cambiar_password", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    op.create_table(
        "entregas_trabajo_final",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "trabajo_final_id", sa.String(36), sa.ForeignKey("trabajos_finales.id"), nullable=False
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("path_storage", sa.String(500), nullable=False),
        sa.Column("nombre_original", sa.String(255), nullable=True),
        sa.Column("checksum_sha256", sa.String(64), nullable=False),
        sa.Column("tamanio_bytes", sa.Integer(), nullable=True),
        sa.Column("comentario_alumno", sa.String(1000), nullable=True),
        sa.Column("fecha_subida", sa.DateTime(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="EN_CORRECCION"),
        sa.Column("devolucion_cpr", sa.Text(), nullable=True),
        sa.Column("corregido_por", sa.String(255), nullable=True),
        sa.Column("fecha_correccion", sa.DateTime(), nullable=True),
        sa.Column("path_correccion", sa.String(500), nullable=True),
        sa.Column("nombre_correccion", sa.String(255), nullable=True),
        sa.Column("checksum_correccion", sa.String(64), nullable=True),
        sa.UniqueConstraint("trabajo_final_id", "version", name="uq_entregas_tf_version"),
    )
    op.create_index(
        "ix_entregas_trabajo_final_trabajo_final_id", "entregas_trabajo_final", ["trabajo_final_id"]
    )

    # Baja del rol ADMIN: se desasigna de seminarios (única FK a usuarios) y se borra.
    op.execute(
        "UPDATE seminarios SET docente_id = NULL "
        "WHERE docente_id IN (SELECT id FROM usuarios WHERE rol = 'ADMIN')"
    )
    op.execute("DELETE FROM usuarios WHERE rol = 'ADMIN'")


def downgrade() -> None:
    op.drop_index("ix_entregas_trabajo_final_trabajo_final_id", "entregas_trabajo_final")
    op.drop_table("entregas_trabajo_final")
    op.drop_column("usuarios", "debe_cambiar_password")
    op.drop_constraint("uq_usuarios_legajo_id", "usuarios", type_="unique")
    op.drop_constraint("fk_usuarios_legajo_id", "usuarios", type_="foreignkey")
    op.drop_column("usuarios", "legajo_id")
