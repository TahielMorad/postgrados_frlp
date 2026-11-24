"""Operación: ejecutar tareas programadas a mano y ver los emails enviados."""
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from database import get_db
from deps import require_roles
from jobs import JOBS
from models.enums import Rol
from models.notificacion import Notificacion
from models.usuario import Usuario
from services.scheduler import ejecutar_job

router = APIRouter(prefix="/admin", tags=["Administración"])

coordinacion = require_roles(Rol.COORDINADOR.value)


@router.get("/jobs")
def listar_jobs(_: Usuario = Depends(coordinacion)):
    return [{"nombre": n, "descripcion": (f.__doc__ or "").strip()} for n, f in JOBS.items()]


@router.post("/jobs/{nombre}/run")
def correr_job(nombre: str, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    if nombre not in JOBS:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"No existe la tarea '{nombre}'.")
    return {"tarea": nombre, "resultado": ejecutar_job(nombre, db)}


@router.get("/notificaciones")
def notificaciones(
    limite: int = Query(50, ge=1, le=500), db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)
):
    filas = db.query(Notificacion).order_by(Notificacion.created_at.desc()).limit(limite).all()
    return [
        {
            "id": n.id,
            "tipo": n.tipo,
            "destinatario": n.destinatario,
            "asunto": n.asunto,
            "cuerpo": n.cuerpo,
            "estado": n.estado,
            "fecha": n.created_at.isoformat() if n.created_at else None,
        }
        for n in filas
    ]
