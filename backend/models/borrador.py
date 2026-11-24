from sqlalchemy import JSON, Column, DateTime, String

from database import Base
from utils import ahora


class BorradorInscripcion(Base):
    """Borrador del formulario público, recuperable por email (RF-CORE-001)."""

    __tablename__ = "borradores_inscripcion"

    email = Column(String(255), primary_key=True)
    datos = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=ahora, onupdate=ahora)
