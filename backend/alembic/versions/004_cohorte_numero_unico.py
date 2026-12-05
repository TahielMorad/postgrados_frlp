"""número de cohorte único por año

Revision ID: 004_cohorte_numero_unico
Revises: 003_rol_alumno
Create Date: 2026-12-05 10:00:00.000000

- cohortes: restricción única (anio, numero). Antes renumera las cohortes que
  repetían número dentro del año: la primera (por fecha de inicio, nombre e id)
  conserva el suyo y las demás reciben los siguientes libres del año. Los números
  de legajo ya emitidos no se tocan.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "004_cohorte_numero_unico"
down_revision: Union[str, None] = "003_rol_alumno"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        WITH ordenadas AS (
            SELECT id, anio, fecha_inicio, nombre,
                   ROW_NUMBER() OVER (
                       PARTITION BY anio, numero
                       ORDER BY fecha_inicio NULLS LAST, nombre, id
                   ) AS pos
            FROM cohortes
        ),
        repetidas AS (
            SELECT id, anio,
                   ROW_NUMBER() OVER (
                       PARTITION BY anio ORDER BY fecha_inicio NULLS LAST, nombre, id
                   ) AS orden
            FROM ordenadas
            WHERE pos > 1
        ),
        maximos AS (
            SELECT anio, MAX(numero) AS maximo FROM cohortes GROUP BY anio
        )
        UPDATE cohortes
        SET numero = maximos.maximo + repetidas.orden
        FROM repetidas
        JOIN maximos ON maximos.anio = repetidas.anio
        WHERE cohortes.id = repetidas.id
        """
    )
    op.create_unique_constraint("uq_cohortes_anio_numero", "cohortes", ["anio", "numero"])


def downgrade() -> None:
    op.drop_constraint("uq_cohortes_anio_numero", "cohortes", type_="unique")
