from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class CohorteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    anio: int
    nombre: str
    numero: int = 1
    inscripcion_abierta: bool
    fecha_inicio: Optional[date] = None


class CohorteCreate(BaseModel):
    anio: int = Field(ge=2000, le=2100)
    nombre: str = Field(min_length=3, max_length=50)
    # Número de cohorte dentro del año; si no se informa se asigna el siguiente.
    numero: Optional[int] = Field(default=None, ge=1, le=999)
    fecha_inicio: Optional[date] = None


class CohorteInscripcionUpdate(BaseModel):
    abierta: bool


class CarreraResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    nombre: str
    tipo: str
    duracion_dias: int
    activa: bool


class CarreraCreate(BaseModel):
    nombre: str = Field(min_length=3, max_length=255)
    tipo: str = Field(pattern="^(ESPECIALIZACION|MAESTRIA|DOCTORADO)$")
