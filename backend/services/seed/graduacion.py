"""Semilla del módulo Graduación: trabajos finales y semáforo inicial."""
from datetime import date

from sqlalchemy.orm import Session

from models.trabajo_final import TrabajoFinal
from services import semaforo_service
from services.seed.core import COHORTE_2024, COHORTE_2025, COHORTE_2026, legajo_por_dni

# (dni, cohorte, tipo, titulo, director, fecha_cpr, resolucion, ultimo_avance)
TRABAJOS = [
    ("25111222", COHORTE_2024, "TFI", "Modelo de gobierno de datos para PyMEs", "Dr. Alejandro Vega", date(2026, 2, 20), "CPR-2026-011", date(2026, 1, 15)),
    ("25222333", COHORTE_2024, "TFI", "Arquitectura de microservicios para gestión hospitalaria", "Mg. Patricia Ruiz", date(2026, 5, 2), "CPR-2026-034", date(2026, 4, 10)),
    ("25666777", COHORTE_2024, "TESIS", "Detección de anomalías en redes IoT con aprendizaje automático", "Dr. Alejandro Vega", date(2026, 8, 30), "CPR-2026-052", date(2026, 7, 1)),
    ("25555666", COHORTE_2024, "TESIS", "Planificación de recursos en clústeres heterogéneos", "Ing. Marcelo Díaz", None, None, date(2026, 6, 1)),
    ("25777888", COHORTE_2024, "TESIS", "Verificación formal de contratos inteligentes", "Dr. Alejandro Vega", None, None, None),
    ("26222333", COHORTE_2025, "TFI", "Tablero de indicadores para la gestión académica", "Esp. Laura Jiménez", None, None, date(2026, 10, 1)),
    ("26666777", COHORTE_2025, "TESIS", "Interoperabilidad de historias clínicas electrónicas", "Mg. Patricia Ruiz", None, None, date(2026, 9, 1)),
    # Alumna de demo (alumno@fenix.test): TFI registrado, sin entregas todavía.
    ("28456789", COHORTE_2026, "TFI", "Gestión de calidad de datos en sistemas académicos", "Esp. Laura Jiménez", None, None, None),
]


def seed(db: Session, recalcular: bool) -> None:
    for dni, cohorte, tipo, titulo, director, fecha_cpr, resolucion, avance in TRABAJOS:
        legajo = legajo_por_dni(db, dni, cohorte)
        if not legajo or legajo.trabajo_final:
            continue
        # Se asigna por la relación para que la sesión no quede con el
        # trabajo_final cacheado en None al recalcular el semáforo.
        legajo.trabajo_final = (
            TrabajoFinal(
                legajo_id=legajo.id,
                tipo=tipo,
                titulo=titulo,
                director=director,
                fecha_aprobacion_cpr=fecha_cpr,
                numero_resolucion=resolucion,
                fecha_ultimo_avance=avance,
                actualizado_por="cpr@fenix.test",
            )
        )
    db.flush()
    if recalcular:
        db.expire_all()
        semaforo_service.recalcular_todos(db)
