import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import relationship

from database import Base
from utils import ahora


class Asistencia(Base):
    __tablename__ = "asistencias"
    __table_args__ = (
        UniqueConstraint("clase_id", "legajo_id", name="uq_asistencia_clase_legajo"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    clase_id = Column(
        String(36), ForeignKey("clases.id", ondelete="CASCADE"), nullable=False
    )
    legajo_id = Column(String(36), ForeignKey("legajos.id"), nullable=False)
    presente = Column(Boolean, nullable=False, default=False)
    updated_at = Column(DateTime, default=ahora, onupdate=ahora)

    clase = relationship("Clase", back_populates="asistencias")
