from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from deps import require_roles
from models.cohorte import Cohorte
from models.enums import Rol
from models.usuario import Usuario
from schemas.cohorte import CohorteCreate, CohorteInscripcionUpdate, CohorteResponse

router = APIRouter(prefix="/cohortes", tags=["Cohortes"])

coordinacion = require_roles(Rol.COORDINADOR.value)


@router.get("", response_model=List[CohorteResponse])
def listar_cohortes(db: Session = Depends(get_db)):
    """Lista públicamente las cohortes (oferta académica), de la más reciente a la más antigua."""
    return db.query(Cohorte).order_by(Cohorte.anio.desc(), Cohorte.numero.desc()).all()


@router.post("", response_model=CohorteResponse, status_code=status.HTTP_201_CREATED)
def crear_cohorte(body: CohorteCreate, db: Session = Depends(get_db), _: Usuario = Depends(coordinacion)):
    if db.query(Cohorte.id).filter(Cohorte.nombre == body.nombre).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe una cohorte con ese nombre.")
    datos = body.model_dump()
    if datos["numero"] is None:
        maximo = db.query(func.max(Cohorte.numero)).filter(Cohorte.anio == body.anio).scalar()
        datos["numero"] = (maximo or 0) + 1
    elif db.query(Cohorte.id).filter(Cohorte.anio == body.anio, Cohorte.numero == datos["numero"]).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe la cohorte número {datos['numero']} del año {body.anio}.",
        )
    cohorte = Cohorte(**datos, inscripcion_abierta=False, ultimo_secuencial=0)
    db.add(cohorte)
    try:
        db.commit()
    except IntegrityError:
        # Dos altas simultáneas tomaron el mismo número: la restricción única lo frena.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Otra cohorte tomó ese número al mismo tiempo. Intentá de nuevo.",
        ) from None
    db.refresh(cohorte)
    return cohorte


@router.patch("/{cohorte_id}/inscripcion", response_model=CohorteResponse)
def abrir_cerrar_inscripcion(
    cohorte_id: str,
    body: CohorteInscripcionUpdate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(coordinacion),
):
    """BR-009: el período de inscripción solo lo abre/cierra el coordinador.
    Abrir una cohorte cierra la inscripción de las demás."""
    cohorte = db.get(Cohorte, cohorte_id)
    if not cohorte:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No encontramos la cohorte.")
    if body.abierta:
        db.query(Cohorte).filter(Cohorte.id != cohorte_id).update({Cohorte.inscripcion_abierta: False})
    cohorte.inscripcion_abierta = body.abierta
    db.commit()
    db.refresh(cohorte)
    return cohorte
