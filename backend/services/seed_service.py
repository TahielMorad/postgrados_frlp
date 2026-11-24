"""Orquesta la carga de datos semilla de cada módulo (idempotente)."""
from sqlalchemy.orm import Session

from services.seed import core, docente, graduacion


def run_seed_data(db: Session) -> None:
    nuevos_legajos = core.seed(db)
    docente.seed(db)
    # El semáforo inicial solo se calcula al sembrar estudiantes nuevos.
    graduacion.seed(db, recalcular=nuevos_legajos > 0)
    db.commit()
