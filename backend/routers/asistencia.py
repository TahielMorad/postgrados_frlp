"""Asistencia por clase con autosave (RF-DOC-002, NFR-P02 < 500ms)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import get_current_user
from models.asistencia import Asistencia
from models.clase import Clase
from models.inscripcion_seminario import InscripcionSeminario
from models.usuario import Usuario
from schemas.seminario import AsistenciaUpdate, ClaseUpdate
from services import asistencia_service
from services.seminario_acceso import obtener_seminario_autorizado

router = APIRouter(prefix="/clases", tags=["Asistencia"])


def _clase_autorizada(db: Session, clase_id: str, usuario: Usuario) -> Clase:
    clase = db.get(Clase, clase_id)
    if not clase:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos la clase.")
    obtener_seminario_autorizado(db, clase.seminario_id, usuario)
    return clase


@router.patch("/{clase_id}")
def editar_fecha_clase(
    clase_id: str, body: ClaseUpdate, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)
):
    clase = _clase_autorizada(db, clase_id, usuario)
    clase.fecha = body.fecha
    db.commit()
    return {"id": clase.id, "fecha": clase.fecha.isoformat()}


@router.delete("/{clase_id}", status_code=status.HTTP_204_NO_CONTENT)
def eliminar_clase(clase_id: str, db: Session = Depends(get_db), usuario: Usuario = Depends(get_current_user)):
    clase = _clase_autorizada(db, clase_id, usuario)
    seminario_id = clase.seminario_id
    db.delete(clase)
    db.flush()
    for i in db.query(InscripcionSeminario).filter(
        InscripcionSeminario.seminario_id == seminario_id, InscripcionSeminario.nota.isnot(None)
    ):
        asistencia_service.recalcular_estado(db, i)
    db.commit()


@router.put("/{clase_id}/asistencias/{legajo_id}")
def marcar_asistencia(
    clase_id: str,
    legajo_id: str,
    body: AsistenciaUpdate,
    db: Session = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
):
    """Guarda una marca Presente/Ausente al instante (sin botón Guardar)."""
    clase = _clase_autorizada(db, clase_id, usuario)
    inscripcion = (
        db.query(InscripcionSeminario)
        .filter(
            InscripcionSeminario.seminario_id == clase.seminario_id,
            InscripcionSeminario.legajo_id == legajo_id,
        )
        .first()
    )
    if not inscripcion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="El estudiante no está inscripto en este seminario."
        )
    asistencia = (
        db.query(Asistencia).filter(Asistencia.clase_id == clase_id, Asistencia.legajo_id == legajo_id).first()
    )
    if asistencia:
        asistencia.presente = body.presente
    else:
        db.add(Asistencia(clase_id=clase_id, legajo_id=legajo_id, presente=body.presente))
    db.flush()
    estado = asistencia_service.recalcular_estado(db, inscripcion)
    presentes = asistencia_service.presentes(db, clase.seminario_id, legajo_id)
    dictadas = asistencia_service.clases_dictadas(db, clase.seminario_id)
    db.commit()
    return {
        "legajoId": legajo_id,
        "claseId": clase_id,
        "presente": body.presente,
        "presentes": presentes,
        "clasesDictadas": dictadas,
        "porcentaje": asistencia_service.calcular_porcentaje(presentes, dictadas),
        "estado": estado,
    }
