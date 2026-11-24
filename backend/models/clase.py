import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, String
from sqlalchemy.orm import relationship

from database import Base
from utils import ahora


class Clase(Base):
    __tablename__ = "clases"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    seminario_id = Column(String(36), ForeignKey("seminarios.id"), nullable=False, index=True)
    fecha = Column(Date, nullable=False)
    created_at = Column(DateTime, default=ahora)

    seminario = relationship("Seminario", back_populates="clases")
    asistencias = relationship(
        "Asistencia", back_populates="clase", cascade="all, delete-orphan"
    )
