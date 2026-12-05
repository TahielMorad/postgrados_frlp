from sqlalchemy import JSON, Column, DateTime, String

from database import Base
from utils import ahora


class BorradorInscripcion(Base):
    """Borrador del formulario público (RF-CORE-001).

    Se recupera solo con el `token` del enlace que se envía al email del
    borrador: así nadie puede leerlo ni pisarlo conociendo únicamente el correo.
    """

    __tablename__ = "borradores_inscripcion"

    email = Column(String(255), primary_key=True)
    datos = Column(JSON, nullable=False)
    token = Column(String(64), unique=True, nullable=True)
    updated_at = Column(DateTime, default=ahora, onupdate=ahora)
