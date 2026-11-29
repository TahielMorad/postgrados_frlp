import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship

from database import Base
from utils import ahora


class TrabajoFinal(Base):
    """RF-GRAD-001: TFI (Especialización) o Tesis (Maestría/Doctorado)."""

    __tablename__ = "trabajos_finales"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    legajo_id = Column(String(36), ForeignKey("legajos.id"), nullable=False, unique=True)
    tipo = Column(String(10), nullable=False)  # TFI | TESIS
    titulo = Column(String(500), nullable=False)
    director = Column(String(255), nullable=True)
    codirector = Column(String(255), nullable=True)
    fecha_aprobacion_cpr = Column(Date, nullable=True)
    numero_resolucion = Column(String(50), nullable=True)
    fecha_ultimo_avance = Column(Date, nullable=True)
    descripcion_ultimo_avance = Column(String(1000), nullable=True)
    actualizado_por = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=ahora)
    updated_at = Column(DateTime, default=ahora, onupdate=ahora)

    legajo = relationship("Legajo", back_populates="trabajo_final")
    entregas = relationship(
        "EntregaTrabajoFinal",
        back_populates="trabajo_final",
        order_by="EntregaTrabajoFinal.version",
    )
