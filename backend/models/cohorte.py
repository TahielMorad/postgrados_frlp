import uuid

from sqlalchemy import Boolean, Column, Date, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from database import Base


class Cohorte(Base):
    __tablename__ = "cohortes"
    # El número de legajo (AA-CCC-SSS) depende de (año, número): no puede repetirse.
    __table_args__ = (UniqueConstraint("anio", "numero", name="uq_cohortes_anio_numero"),)

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    anio = Column(Integer, nullable=False)
    nombre = Column(String(50), nullable=False, unique=True)
    inscripcion_abierta = Column(Boolean, default=False, nullable=False)
    fecha_inicio = Column(Date, nullable=True)
    # Número de cohorte dentro del año (formato de legajo AA-CCC-SSS).
    numero = Column(Integer, nullable=False, default=1)
    # Último secuencial asignado a un número de legajo de esta cohorte.
    ultimo_secuencial = Column(Integer, nullable=False, default=0)

    legajos = relationship("Legajo", back_populates="cohorte")
