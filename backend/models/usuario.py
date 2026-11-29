import uuid

from sqlalchemy import Boolean, Column, ForeignKey, String
from sqlalchemy.orm import relationship

from database import Base


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    nombre = Column(String(100), nullable=False)
    rol = Column(String(30), nullable=False)  # COORDINADOR, DOCENTE, CPR, ALUMNO
    activo = Column(Boolean, default=True, nullable=False)
    # Solo para ALUMNO: el legajo del estudiante (la cuenta se crea al aprobar el legajo).
    legajo_id = Column(String(36), ForeignKey("legajos.id"), nullable=True, unique=True)
    # La cuenta del alumno nace con una contraseña provisoria enviada por email.
    debe_cambiar_password = Column(Boolean, default=False, nullable=False)

    legajo = relationship("Legajo", foreign_keys=[legajo_id])
