"""Endpoints públicos del formulario de inscripción (sin login, NFR-S01)."""
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from pydantic import EmailStr
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models.carrera import Carrera
from rate_limit import limiter
from schemas.legajo import MEDIOS_CONOCIMIENTO, BorradorRequest
from services import inscripcion_service

router = APIRouter(prefix="/inscripciones", tags=["Inscripción pública"])


@router.get("/opciones")
def opciones_formulario(db: Session = Depends(get_db)):
    """Carreras disponibles, medios de conocimiento y cohorte abierta."""
    carreras = db.query(Carrera).filter(Carrera.activa.is_(True)).order_by(Carrera.nombre).all()
    try:
        cohorte = inscripcion_service.cohorte_con_inscripcion_abierta(db)
        cohorte_abierta = {"id": cohorte.id, "nombre": cohorte.nombre}
    except HTTPException:
        cohorte_abierta = None
    return {
        "carreras": [{"id": c.id, "nombre": c.nombre, "tipo": c.tipo} for c in carreras],
        "mediosConocimiento": MEDIOS_CONOCIMIENTO,
        "cohorteAbierta": cohorte_abierta,
    }


@router.put("/borrador")
@limiter.limit("60/hour")
def guardar_borrador(request: Request, body: BorradorRequest, db: Session = Depends(get_db)):
    """Guarda el formulario a medio completar (RF-CORE-001: recuperación de borrador)."""
    if len(str(body.datos)) > 20_000:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="El borrador es demasiado grande.")
    inscripcion_service.guardar_borrador(db, body.email, body.datos)
    return {"mensaje": "Borrador guardado. Podés recuperarlo ingresando el mismo correo."}


@router.get("/borrador")
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def recuperar_borrador(request: Request, email: EmailStr = Query(...), db: Session = Depends(get_db)):
    borrador = inscripcion_service.obtener_borrador(db, email)
    if not borrador:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No encontramos un borrador guardado para este correo.",
        )
    return {"email": borrador.email, "datos": borrador.datos}
