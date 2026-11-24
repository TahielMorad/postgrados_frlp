import uuid

from sqlalchemy import Boolean, Column, Date, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from database import Base


class Seminario(Base):
    __tablename__ = "seminarios"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    nombre = Column(String(255), nullable=False)
    codigo = Column(String(30), nullable=True)
    horas_catedra = Column(Integer, nullable=True)
    # Solo los obligatorios cuentan para graduación y semáforo.
    obligatorio = Column(Boolean, nullable=False, default=True)
    carrera_id = Column(String(36), ForeignKey("carreras.id"), nullable=False)
    cohorte_id = Column(String(36), ForeignKey("cohortes.id"), nullable=False)
    docente_id = Column(String(36), ForeignKey("usuarios.id"), nullable=True)
    # RF-DOC-001: link único de acceso del docente.
    token_acceso = Column(String(64), unique=True, nullable=False)
    fecha_inicio = Column(Date, nullable=True)
    fecha_fin = Column(Date, nullable=True)
    fecha_limite_actas = Column(Date, nullable=True)

    carrera = relationship("Carrera")
    cohorte = relationship("Cohorte")
    docente = relationship("Usuario")
    clases = relationship("Clase", back_populates="seminario", order_by="Clase.fecha")
    inscripciones = relationship("InscripcionSeminario", back_populates="seminario")
