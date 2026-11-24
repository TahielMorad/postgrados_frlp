import uuid

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from database import Base
from utils import ahora


class Legajo(Base):
    __tablename__ = "legajos"
    __table_args__ = (
        # RF-CORE-001: DNI único en la cohorte; email único en la cohorte.
        UniqueConstraint("dni", "cohorte_id", name="uq_legajos_dni_cohorte"),
        UniqueConstraint("email", "cohorte_id", name="uq_legajos_email_cohorte"),
    )

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    numero_legajo = Column(String(20), unique=True, nullable=True, index=True)
    numero_seguimiento = Column(String(30), unique=True, nullable=True)
    # Token secreto con el que el aspirante opera su legajo sin login.
    token_aspirante = Column(String(64), unique=True, nullable=True)
    cohorte_id = Column(String(36), ForeignKey("cohortes.id"), nullable=True)
    carrera_id = Column(String(36), ForeignKey("carreras.id"), nullable=True)
    carrera_secundaria_id = Column(String(36), ForeignKey("carreras.id"), nullable=True)
    dni = Column(String(20), nullable=False, index=True)
    tipo_documento = Column(String(20), nullable=True, default="DNI")
    nacionalidad = Column(String(100), nullable=True)
    apellido = Column(String(100), nullable=False)
    nombre = Column(String(100), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    email_alternativo = Column(String(255), nullable=True)
    telefono_movil = Column(String(50), nullable=True)
    telefono_fijo = Column(String(50), nullable=True)
    domicilio = Column(String(255), nullable=True)
    ciudad = Column(String(100), nullable=True)
    provincia = Column(String(100), nullable=True)
    pais = Column(String(100), nullable=True)
    titulo_grado = Column(String(255), nullable=True)
    titulo_posgrado = Column(String(255), nullable=True)
    # Nombre de la carrera principal (desnormalizado, por compatibilidad).
    carrera_elegida = Column(String(255), nullable=True)
    medio_conocimiento = Column(String(100), nullable=True)
    motivacion = Column(Text, nullable=True)
    solicita_beca = Column(Boolean, default=False)
    tipo_beca = Column(String(20), nullable=True)
    estado = Column(String(30), nullable=False, default="BORRADOR")
    tipo_carrera = Column(String(30), nullable=True)
    fecha_inscripcion = Column(DateTime, default=ahora)
    fecha_envio = Column(DateTime, nullable=True)
    # BR-005: la reserva vence a los 30 días desde "Completado".
    fecha_completado = Column(DateTime, nullable=True)
    fecha_inicio_cursada = Column(Date, nullable=True)
    fecha_graduacion = Column(Date, nullable=True)
    fecha_baja = Column(Date, nullable=True)
    # RF-GRAD-002 / BR-008
    semaforo = Column(String(10), nullable=False, default="VERDE")
    semaforo_manual = Column(Boolean, nullable=False, default=False)
    # Nivel calculado vigente cuando el coordinador asignó VERDE manualmente.
    semaforo_nivel_ignorado = Column(String(10), nullable=True)
    semaforo_actualizado = Column(DateTime, nullable=True)

    cohorte = relationship("Cohorte", back_populates="legajos")
    carrera = relationship("Carrera", foreign_keys=[carrera_id])
    carrera_secundaria = relationship("Carrera", foreign_keys=[carrera_secundaria_id])
    # BR-006: los documentos se conservan; no se borran en cascada.
    documentos = relationship("Documento", back_populates="legajo")
    auditorias = relationship(
        "AuditoriaLegajo",
        back_populates="legajo",
        cascade="all, delete-orphan",
        order_by="AuditoriaLegajo.created_at",
    )
    trabajo_final = relationship("TrabajoFinal", back_populates="legajo", uselist=False)
    inscripciones_seminario = relationship("InscripcionSeminario", back_populates="legajo")
