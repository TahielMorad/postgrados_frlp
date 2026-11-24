import uuid

from sqlalchemy import Column, DateTime, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from database import Base


class InscripcionSeminario(Base):
    __tablename__ = "inscripciones_seminario"
    __table_args__ = (
        UniqueConstraint("seminario_id", "legajo_id", name="uq_inscripcion_seminario_legajo"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    seminario_id = Column(String(36), ForeignKey("seminarios.id"), nullable=False)
    legajo_id = Column(String(36), ForeignKey("legajos.id"), nullable=False)
    nota = Column(Numeric(3, 1), nullable=True)
    # CURSANDO | APROBADO | DESAPROBADO
    estado = Column(String(20), nullable=False, default="CURSANDO")
    fecha_nota = Column(DateTime, nullable=True)

    seminario = relationship("Seminario", back_populates="inscripciones")
    legajo = relationship("Legajo", back_populates="inscripciones_seminario")
