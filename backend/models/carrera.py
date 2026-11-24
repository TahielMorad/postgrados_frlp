import uuid

from sqlalchemy import Boolean, Column, Integer, String

from database import Base


class Carrera(Base):
    __tablename__ = "carreras"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    nombre = Column(String(255), nullable=False, unique=True)
    # ESPECIALIZACION | MAESTRIA | DOCTORADO
    tipo = Column(String(30), nullable=False)
    duracion_dias = Column(Integer, nullable=False)
    activa = Column(Boolean, nullable=False, default=True)
