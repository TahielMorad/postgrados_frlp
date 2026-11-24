"""Tareas diarias del módulo Core (RF-CORE-003)."""
from sqlalchemy.orm import Session

from models.enums import EstadoLegajo
from models.legajo import Legajo
from services import asistencia_service, legajo_workflow


def vencer_reservas(db: Session) -> dict:
    """BR-005: Completado hace más de 30 días -> Vencido + aviso al coordinador."""
    vencidos = legajo_workflow.reservas_vencidas(db)
    for legajo in vencidos:
        legajo_workflow.aplicar_transicion(
            db,
            legajo,
            EstadoLegajo.VENCIDO.value,
            legajo_workflow.SISTEMA,
            "sistema",
            "Reserva de vacante vencida (30 días corridos sin matricular).",
        )
    return {"vencidos": len(vencidos)}


def graduar_estudiantes(db: Session) -> dict:
    """Activo -> Graduado cuando aprobó todos los seminarios obligatorios y
    su trabajo final tiene fecha de aprobación CPR."""
    graduados = 0
    activos = db.query(Legajo).filter(Legajo.estado == EstadoLegajo.ACTIVO.value).all()
    for legajo in activos:
        tf = legajo.trabajo_final
        if not tf or not tf.fecha_aprobacion_cpr:
            continue
        if not asistencia_service.aprobo_todos_los_obligatorios(db, legajo):
            continue
        legajo_workflow.aplicar_transicion(
            db,
            legajo,
            EstadoLegajo.GRADUADO.value,
            legajo_workflow.SISTEMA,
            "sistema",
            "Requisitos de graduación completos.",
        )
        graduados += 1
    return {"graduados": graduados}


JOBS = {
    "vencer_reservas": vencer_reservas,
    "graduar_estudiantes": graduar_estudiantes,
}
