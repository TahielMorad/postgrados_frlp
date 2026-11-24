from datetime import date
from typing import Optional, Union

from pydantic import BaseModel, Field, model_validator


class SeminarioBase(BaseModel):
    nombre: str = Field(min_length=3, max_length=255)
    codigo: Optional[str] = Field(default=None, max_length=30)
    horasCatedra: Optional[int] = Field(default=None, ge=1, le=1000)
    carreraId: str
    cohorteId: str
    docenteId: Optional[str] = None
    obligatorio: bool = True
    fechaInicio: Optional[date] = None
    fechaFin: Optional[date] = None
    fechaLimiteActas: Optional[date] = None

    @model_validator(mode="after")
    def _fechas(self):
        if self.fechaInicio and self.fechaFin and self.fechaFin < self.fechaInicio:
            raise ValueError("La fecha de fin no puede ser anterior a la de inicio")
        if self.fechaFin and self.fechaLimiteActas and self.fechaLimiteActas < self.fechaFin:
            raise ValueError("La fecha límite de actas no puede ser anterior a la de fin")
        return self


class SeminarioCreate(SeminarioBase):
    pass


class SeminarioUpdate(SeminarioBase):
    pass


class ClaseCreate(BaseModel):
    fecha: Optional[date] = None


class ClaseUpdate(BaseModel):
    fecha: date


class AsistenciaUpdate(BaseModel):
    presente: bool


class CalificacionUpdate(BaseModel):
    # Se acepta texto para poder devolver un error descriptivo ("abc", "7.55").
    nota: Union[str, float, int, None] = None
