from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


class TrabajoFinalBase(BaseModel):
    tipo: Literal["TFI", "TESIS"]
    titulo: str = Field(min_length=5, max_length=500)
    director: Optional[str] = Field(default=None, max_length=255)
    codirector: Optional[str] = Field(default=None, max_length=255)
    fechaAprobacionCpr: Optional[date] = None
    numeroResolucion: Optional[str] = Field(default=None, max_length=50)

    @field_validator("director", "codirector", "numeroResolucion")
    @classmethod
    def _vacio(cls, v: str | None) -> str | None:
        return (v or "").strip() or None


class TrabajoFinalCreate(TrabajoFinalBase):
    legajoId: str


class TrabajoFinalUpdate(TrabajoFinalBase):
    pass


class AvanceCreate(BaseModel):
    fecha: Optional[date] = None
    descripcion: str = Field(min_length=3, max_length=1000)


class SemaforoVerdeRequest(BaseModel):
    comentario: Optional[str] = Field(default=None, max_length=1000)
