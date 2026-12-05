"""Endpoints públicos del formulario de inscripción (sin login, NFR-S01)."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from deps import get_borrador_token
from models.carrera import Carrera
from rate_limit import limiter
from schemas.legajo import MEDIOS_CONOCIMIENTO, BorradorRequest, RecuperarAccesoRequest
from services import inscripcion_service

router = APIRouter(prefix="/inscripciones", tags=["Inscripción pública"])

MENSAJE_RECUPERAR_ACCESO = (
    "Si los datos coinciden con una preinscripción en curso, en unos minutos vas a "
    "recibir un email en el correo registrado con un enlace nuevo de acceso."
)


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
def guardar_borrador(
    request: Request,
    body: BorradorRequest,
    response: Response,
    db: Session = Depends(get_db),
    token: str | None = Depends(get_borrador_token),
):
    """Guarda el formulario a medio completar (RF-CORE-001: recuperación de borrador).

    Sin el token del enlace no se puede pisar un borrador ajeno: se responde
    siempre lo mismo y el enlace llega solo al correo indicado.
    """
    if len(str(body.datos)) > 20_000:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="El borrador es demasiado grande.")
    if inscripcion_service.guardar_borrador(db, body.email, body.datos, token):
        return {"mensaje": "Borrador guardado.", "actualizado": True}
    response.status_code = status.HTTP_202_ACCEPTED
    return {
        "mensaje": (
            "Te enviamos un email a ese correo con el enlace para retomar tu borrador. "
            "Abrilo para seguir completándolo y guardar los cambios."
        ),
        "actualizado": False,
    }


@router.get("/borrador")
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def recuperar_borrador(
    request: Request,
    db: Session = Depends(get_db),
    token: str | None = Depends(get_borrador_token),
):
    """Devuelve el borrador del enlace enviado por email (header X-Borrador-Token).

    No se busca por correo: sin token válido es 404 y no se revela si existe."""
    borrador = inscripcion_service.obtener_borrador(db, token)
    if not borrador:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="El enlace del borrador no es válido. Abrí el último enlace que te enviamos por email.",
        )
    return {"email": borrador.email, "datos": borrador.datos}


@router.post("/recuperar-acceso", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit(settings.RATE_LIMIT_INSCRIPCION)
def recuperar_acceso(request: Request, body: RecuperarAccesoRequest, db: Session = Depends(get_db)):
    """El aspirante que perdió el enlace pide uno nuevo con email + documento.

    La respuesta es siempre la misma (exista o no la preinscripción) y el
    enlace solo viaja al email registrado en el legajo."""
    inscripcion_service.reenviar_acceso(db, body.email, body.numeroDocumento)
    return {"mensaje": MENSAJE_RECUPERAR_ACCESO}
