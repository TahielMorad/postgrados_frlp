"""esquema completo SRS-001 (core, docente, graduación, analytics)

Revision ID: 002_esquema_completo
Revises: 001_initial_schema
Create Date: 2026-11-21 10:00:00.000000

Crea de una sola vez todas las tablas de los módulos, para que el trabajo
en paralelo de cada módulo no genere migraciones en conflicto.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_esquema_completo"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── Carreras ──────────────────────────────────────────────────────────
    op.create_table(
        "carreras",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False, unique=True),
        sa.Column("tipo", sa.String(30), nullable=False),
        sa.Column("duracion_dias", sa.Integer(), nullable=False),
        sa.Column("activa", sa.Boolean(), nullable=False, server_default=sa.true()),
    )

    # ── Cohortes ──────────────────────────────────────────────────────────
    op.add_column("cohortes", sa.Column("numero", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("cohortes", sa.Column("ultimo_secuencial", sa.Integer(), nullable=False, server_default="0"))

    # ── Legajos ───────────────────────────────────────────────────────────
    nuevas = [
        sa.Column("numero_seguimiento", sa.String(30), nullable=True),
        sa.Column("token_aspirante", sa.String(64), nullable=True),
        sa.Column("carrera_id", sa.String(36), sa.ForeignKey("carreras.id"), nullable=True),
        sa.Column("carrera_secundaria_id", sa.String(36), sa.ForeignKey("carreras.id"), nullable=True),
        sa.Column("tipo_documento", sa.String(20), nullable=True, server_default="DNI"),
        sa.Column("nacionalidad", sa.String(100), nullable=True),
        sa.Column("email_alternativo", sa.String(255), nullable=True),
        sa.Column("fecha_envio", sa.DateTime(), nullable=True),
        sa.Column("fecha_completado", sa.DateTime(), nullable=True),
        sa.Column("fecha_inicio_cursada", sa.Date(), nullable=True),
        sa.Column("fecha_graduacion", sa.Date(), nullable=True),
        sa.Column("fecha_baja", sa.Date(), nullable=True),
        sa.Column("semaforo", sa.String(10), nullable=False, server_default="VERDE"),
        sa.Column("semaforo_manual", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("semaforo_nivel_ignorado", sa.String(10), nullable=True),
        sa.Column("semaforo_actualizado", sa.DateTime(), nullable=True),
    ]
    for columna in nuevas:
        op.add_column("legajos", columna)
    op.alter_column("legajos", "estado", server_default="BORRADOR")
    op.create_unique_constraint("uq_legajos_numero_seguimiento", "legajos", ["numero_seguimiento"])
    op.create_unique_constraint("uq_legajos_token_aspirante", "legajos", ["token_aspirante"])
    op.create_unique_constraint("uq_legajos_dni_cohorte", "legajos", ["dni", "cohorte_id"])
    op.create_unique_constraint("uq_legajos_email_cohorte", "legajos", ["email", "cohorte_id"])
    # Índices que declaraban los modelos y faltaban en la 001.
    op.create_index("ix_legajos_dni", "legajos", ["dni"])
    op.create_index("ix_legajos_email", "legajos", ["email"])
    op.create_index("ix_legajos_numero_legajo", "legajos", ["numero_legajo"])
    op.create_index("ix_legajos_estado", "legajos", ["estado"])
    op.create_index("ix_legajos_cohorte_id", "legajos", ["cohorte_id"])
    op.create_index("ix_usuarios_email", "usuarios", ["email"])

    # ── Documentos: BR-006 (sin borrado en cascada) + un documento por tipo ──
    op.execute(
        """
        DELETE FROM documentos d
        USING documentos d2
        WHERE d.legajo_id = d2.legajo_id AND d.tipo = d2.tipo
          AND (d.fecha_subida < d2.fecha_subida OR (d.fecha_subida = d2.fecha_subida AND d.id < d2.id))
        """
    )
    op.drop_constraint("documentos_legajo_id_fkey", "documentos", type_="foreignkey")
    op.create_foreign_key(
        "documentos_legajo_id_fkey", "documentos", "legajos", ["legajo_id"], ["id"], ondelete="RESTRICT"
    )
    op.create_unique_constraint("uq_documentos_legajo_tipo", "documentos", ["legajo_id", "tipo"])

    # ── Borradores del formulario público ────────────────────────────────
    op.create_table(
        "borradores_inscripcion",
        sa.Column("email", sa.String(255), primary_key=True),
        sa.Column("datos", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    # ── MOD-B: seminarios, clases, asistencias, inscripciones ────────────
    op.create_table(
        "seminarios",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("nombre", sa.String(255), nullable=False),
        sa.Column("codigo", sa.String(30), nullable=True),
        sa.Column("horas_catedra", sa.Integer(), nullable=True),
        sa.Column("obligatorio", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("carrera_id", sa.String(36), sa.ForeignKey("carreras.id"), nullable=False),
        sa.Column("cohorte_id", sa.String(36), sa.ForeignKey("cohortes.id"), nullable=False),
        sa.Column("docente_id", sa.String(36), sa.ForeignKey("usuarios.id"), nullable=True),
        sa.Column("token_acceso", sa.String(64), nullable=False, unique=True),
        sa.Column("fecha_inicio", sa.Date(), nullable=True),
        sa.Column("fecha_fin", sa.Date(), nullable=True),
        sa.Column("fecha_limite_actas", sa.Date(), nullable=True),
    )
    op.create_index("ix_seminarios_docente_id", "seminarios", ["docente_id"])

    op.create_table(
        "inscripciones_seminario",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("seminario_id", sa.String(36), sa.ForeignKey("seminarios.id"), nullable=False),
        sa.Column("legajo_id", sa.String(36), sa.ForeignKey("legajos.id"), nullable=False),
        sa.Column("nota", sa.Numeric(3, 1), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="CURSANDO"),
        sa.Column("fecha_nota", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("seminario_id", "legajo_id", name="uq_inscripcion_seminario_legajo"),
    )
    op.create_index("ix_inscripciones_seminario_legajo_id", "inscripciones_seminario", ["legajo_id"])

    op.create_table(
        "clases",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("seminario_id", sa.String(36), sa.ForeignKey("seminarios.id"), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_clases_seminario_id", "clases", ["seminario_id"])

    op.create_table(
        "asistencias",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("clase_id", sa.String(36), sa.ForeignKey("clases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("legajo_id", sa.String(36), sa.ForeignKey("legajos.id"), nullable=False),
        sa.Column("presente", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
        sa.UniqueConstraint("clase_id", "legajo_id", name="uq_asistencia_clase_legajo"),
    )

    # ── MOD-C: trabajos finales ───────────────────────────────────────────
    op.create_table(
        "trabajos_finales",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("legajo_id", sa.String(36), sa.ForeignKey("legajos.id"), nullable=False, unique=True),
        sa.Column("tipo", sa.String(10), nullable=False),
        sa.Column("titulo", sa.String(500), nullable=False),
        sa.Column("director", sa.String(255), nullable=True),
        sa.Column("codirector", sa.String(255), nullable=True),
        sa.Column("fecha_aprobacion_cpr", sa.Date(), nullable=True),
        sa.Column("numero_resolucion", sa.String(50), nullable=True),
        sa.Column("fecha_ultimo_avance", sa.Date(), nullable=True),
        sa.Column("descripcion_ultimo_avance", sa.String(1000), nullable=True),
        sa.Column("actualizado_por", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("updated_at", sa.DateTime(), nullable=True),
    )

    # ── Notificaciones (log de emails y deduplicación) ───────────────────
    op.create_table(
        "notificaciones",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("tipo", sa.String(50), nullable=False),
        sa.Column("destinatario", sa.String(255), nullable=False),
        sa.Column("asunto", sa.String(255), nullable=False),
        sa.Column("cuerpo", sa.Text(), nullable=True),
        sa.Column("referencia", sa.String(255), nullable=True),
        sa.Column("estado", sa.String(20), nullable=False, server_default="ENVIADO"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_notificaciones_tipo", "notificaciones", ["tipo"])
    op.create_index("ix_notificaciones_referencia", "notificaciones", ["referencia"])


def downgrade() -> None:
    op.drop_table("notificaciones")
    op.drop_table("trabajos_finales")
    op.drop_table("asistencias")
    op.drop_table("clases")
    op.drop_table("inscripciones_seminario")
    op.drop_table("seminarios")
    op.drop_table("borradores_inscripcion")

    op.drop_constraint("uq_documentos_legajo_tipo", "documentos", type_="unique")
    op.drop_constraint("documentos_legajo_id_fkey", "documentos", type_="foreignkey")
    op.create_foreign_key(
        "documentos_legajo_id_fkey", "documentos", "legajos", ["legajo_id"], ["id"], ondelete="CASCADE"
    )

    op.drop_index("ix_usuarios_email", "usuarios")
    for indice in ("ix_legajos_cohorte_id", "ix_legajos_estado", "ix_legajos_numero_legajo", "ix_legajos_email", "ix_legajos_dni"):
        op.drop_index(indice, "legajos")
    for constraint in (
        "uq_legajos_email_cohorte",
        "uq_legajos_dni_cohorte",
        "uq_legajos_token_aspirante",
        "uq_legajos_numero_seguimiento",
    ):
        op.drop_constraint(constraint, "legajos", type_="unique")
    op.alter_column("legajos", "estado", server_default="PENDIENTE")
    for columna in (
        "semaforo_actualizado",
        "semaforo_nivel_ignorado",
        "semaforo_manual",
        "semaforo",
        "fecha_baja",
        "fecha_graduacion",
        "fecha_inicio_cursada",
        "fecha_completado",
        "fecha_envio",
        "email_alternativo",
        "nacionalidad",
        "tipo_documento",
        "carrera_secundaria_id",
        "carrera_id",
        "token_aspirante",
        "numero_seguimiento",
    ):
        op.drop_column("legajos", columna)

    op.drop_column("cohortes", "ultimo_secuencial")
    op.drop_column("cohortes", "numero")
    op.drop_table("carreras")
