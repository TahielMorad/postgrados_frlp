from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from database import get_db
from deps import require_roles
from models.carrera import Carrera
from models.enums import DURACION_DIAS_POR_TIPO, Rol
from models.usuario import Usuario
from schemas.cohorte import CarreraCreate, CarreraResponse

router = APIRouter(prefix="/carreras", tags=["Carreras"])


@router.get("", response_model=List[CarreraResponse])
def listar_carreras(db: Session = Depends(get_db)):
    """Oferta de carreras (pública: la usa el formulario de inscripción)."""
    return db.query(Carrera).order_by(Carrera.nombre).all()


@router.post("", response_model=CarreraResponse, status_code=status.HTTP_201_CREATED)
def crear_carrera(
    body: CarreraCreate,
    db: Session = Depends(get_db),
    _: Usuario = Depends(require_roles(Rol.COORDINADOR.value)),
):
    if db.query(Carrera.id).filter(Carrera.nombre == body.nombre).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ya existe una carrera con ese nombre.")
    carrera = Carrera(nombre=body.nombre, tipo=body.tipo, duracion_dias=DURACION_DIAS_POR_TIPO[body.tipo])
    db.add(carrera)
    db.commit()
    db.refresh(carrera)
    return carrera
