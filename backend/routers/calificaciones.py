"""Carga de calificaciones finales (RF-DOC-003, BR-003)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models.inscripcion_seminario import InscripcionSeminario
from models.usuario import Usuario
from schemas.seminario import CalificacionUpdate
from services import asistencia_service
from services.seminario_acceso import obtener_seminario_autorizado
from utils import ahora

router = APIRouter(prefix="/seminarios", tags=["Calificaciones"])


@router.put("/{seminario_id}/calificaciones/{legajo_id}")
def cargar_nota(
    seminario_id: str,
    legajo_id: str,
    body: CalificacionUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Nota de 1 a 10 con hasta 1 decimal. Estado: Aprobado si nota >= 4 y
    asistencia >= 75%; Desaprobado si nota < 4 (o asistencia insuficiente).
    Enviar nota vacía (null o "") borra la nota."""
    seminario = obtener_seminario_autorizado(db, seminario_id, usuario)
    inscripcion = (
        db.query(InscripcionSeminario)
        .filter(InscripcionSeminario.seminario_id == seminario.id, InscripcionSeminario.legajo_id == legajo_id)
        .first()
    )
    if not inscripcion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="El estudiante no está inscripto en este seminario."
        )

    if body.nota is None or (isinstance(body.nota, str) and not body.nota.strip()):
        inscripcion.nota = None
        inscripcion.fecha_nota = None
    else:
        try:
            inscripcion.nota = asistencia_service.validar_nota(body.nota)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
        inscripcion.fecha_nota = ahora()

    estado = asistencia_service.recalcular_estado(db, inscripcion)
    porcentaje = asistencia_service.porcentaje_asistencia(db, seminario.id, legajo_id)
    db.commit()
    return {
        "legajoId": legajo_id,
        "nota": float(inscripcion.nota) if inscripcion.nota is not None else None,
        "porcentaje": porcentaje,
        "estado": estado,
        "motivo": (
            "Asistencia menor al 75%"
            if estado == "DESAPROBADO" and inscripcion.nota is not None and inscripcion.nota >= 4
            else None
        ),
    }
