import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

# Opciones de "¿Cómo conociste la oferta?" (RF-CORE-001: opciones definidas).
MEDIOS_CONOCIMIENTO = [
    "Sitio web de la UTN",
    "Redes sociales",
    "Correo electrónico",
    "Recomendación de un docente",
    "Recomendación de un estudiante o graduado",
    "Evento o charla informativa",
    "Otro",
]

# Solo dígitos ASCII: \d aceptaría también dígitos Unicode (ancho completo, árabes).
_RE_DOCUMENTO = re.compile(r"[0-9]{7,8}")
_RE_TELEFONO = re.compile(r"^\+?[\d\s()-]{8,20}$")


def _numero_documento(valor: str | None) -> str:
    valor = (valor or "").strip()
    if not _RE_DOCUMENTO.fullmatch(valor):
        raise ValueError("El documento debe tener 7 u 8 dígitos, sin puntos")
    # Sin ceros a la izquierda: 01222333 y 1222333 son el mismo documento.
    # Tras normalizar también deben quedar 7 u 8 dígitos.
    valor = valor.lstrip("0")
    if not _RE_DOCUMENTO.fullmatch(valor):
        raise ValueError("El documento debe tener 7 u 8 dígitos, sin puntos ni ceros a la izquierda")
    return valor


def _texto(valor: str | None, minimo: int, mensaje: str) -> str:
    valor = (valor or "").strip()
    if len(valor) < minimo:
        raise ValueError(mensaje)
    return valor


class LegajoCreate(BaseModel):
    """Formulario público de preinscripción (RF-CORE-001)."""

    nombre: str
    apellido: str
    nacionalidad: str
    tipoDocumento: Literal["DNI", "PASAPORTE"] = "DNI"
    numeroDocumento: str
    telefonoMovil: str
    telefonoFijo: Optional[str] = None
    emailPrincipal: EmailStr
    emailAlternativo: EmailStr
    direccion: str
    ciudad: str
    provincia: str
    pais: str
    tituloGrado: str
    tituloPosgrado: Optional[str] = None
    carreras: list[str] = Field(default_factory=list)
    medioConocimiento: str
    motivacion: str
    solicitaBeca: bool = False
    porcentajeBeca: Optional[Literal["", "30", "100"]] = None

    @field_validator("nombre")
    @classmethod
    def _nombre(cls, v: str) -> str:
        return _texto(v, 2, "El nombre debe tener al menos 2 caracteres")

    @field_validator("apellido")
    @classmethod
    def _apellido(cls, v: str) -> str:
        return _texto(v, 2, "El apellido debe tener al menos 2 caracteres")

    @field_validator("nacionalidad")
    @classmethod
    def _nacionalidad(cls, v: str) -> str:
        return _texto(v, 2, "Ingresá tu nacionalidad")

    @field_validator("numeroDocumento")
    @classmethod
    def _documento(cls, v: str) -> str:
        return _numero_documento(v)

    @field_validator("telefonoMovil")
    @classmethod
    def _movil(cls, v: str) -> str:
        v = (v or "").strip()
        if not _RE_TELEFONO.match(v):
            raise ValueError("Ingresá un teléfono móvil válido")
        return v

    @field_validator("telefonoFijo")
    @classmethod
    def _fijo(cls, v: str | None) -> str | None:
        v = (v or "").strip()
        if v and not _RE_TELEFONO.match(v):
            raise ValueError("Ingresá un teléfono fijo válido")
        return v or None

    @field_validator("emailPrincipal", "emailAlternativo")
    @classmethod
    def _email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("direccion")
    @classmethod
    def _direccion(cls, v: str) -> str:
        return _texto(v, 3, "Ingresá una dirección válida")

    @field_validator("ciudad")
    @classmethod
    def _ciudad(cls, v: str) -> str:
        return _texto(v, 2, "Ingresá una ciudad")

    @field_validator("provincia")
    @classmethod
    def _provincia(cls, v: str) -> str:
        return _texto(v, 2, "Ingresá una provincia")

    @field_validator("pais")
    @classmethod
    def _pais(cls, v: str) -> str:
        return _texto(v, 2, "Ingresá un país")

    @field_validator("tituloGrado")
    @classmethod
    def _titulo(cls, v: str) -> str:
        return _texto(v, 3, "Ingresá tu título de grado")

    @field_validator("tituloPosgrado")
    @classmethod
    def _titulo_posgrado(cls, v: str | None) -> str | None:
        return (v or "").strip() or None

    @field_validator("carreras")
    @classmethod
    def _carreras(cls, v: list[str]) -> list[str]:
        unicas = list(dict.fromkeys(c for c in v if c))
        if not unicas:
            raise ValueError("Seleccioná al menos una carrera")
        if len(unicas) > 2:  # BR-001
            raise ValueError("Podés seleccionar como máximo dos carreras")
        return unicas

    @field_validator("medioConocimiento")
    @classmethod
    def _medio(cls, v: str) -> str:
        if v not in MEDIOS_CONOCIMIENTO:
            raise ValueError("Seleccioná cómo conociste la oferta")
        return v

    @field_validator("motivacion")
    @classmethod
    def _motivacion(cls, v: str) -> str:
        return _texto(v, 50, "La motivación debe tener al menos 50 caracteres")

    @model_validator(mode="after")
    def _cruzadas(self) -> "LegajoCreate":
        if self.emailPrincipal == self.emailAlternativo:
            raise ValueError("El correo alternativo debe ser diferente al principal")
        if self.solicitaBeca and not self.porcentajeBeca:
            raise ValueError("Seleccioná el porcentaje de beca solicitado (30% o 100%)")
        if not self.solicitaBeca:
            self.porcentajeBeca = None
        return self


class LegajoCreateResponse(BaseModel):
    id: str
    token: str
    numeroSeguimiento: str
    mensaje: str


class LegajoUpdateEstado(BaseModel):
    estado: str
    comentario: Optional[str] = None


class LegajoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    numeroLegajo: Optional[str] = None
    numeroSeguimiento: Optional[str] = None
    dni: str
    apellido: str
    nombre: str
    email: str
    estado: str
    cohorte: Optional[str] = None
    cohorteId: Optional[str] = None
    carrera: Optional[str] = None
    carreraId: Optional[str] = None
    tipoCarrera: Optional[str] = None
    tieneBeca: bool = False
    semaforo: str = "VERDE"
    fechaInscripcion: str


class LegajoPagina(BaseModel):
    items: list[LegajoResponse]
    total: int
    pagina: int
    tamanio: int


class RecuperarAccesoRequest(BaseModel):
    """Pedido de un enlace nuevo de acceso a la preinscripción.

    Se normaliza igual que en el formulario de inscripción."""

    email: EmailStr
    numeroDocumento: str

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return v.strip().lower()

    @field_validator("numeroDocumento")
    @classmethod
    def _documento(cls, v: str) -> str:
        return _numero_documento(v)


class BorradorRequest(BaseModel):
    email: EmailStr
    datos: dict

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return v.strip().lower()
