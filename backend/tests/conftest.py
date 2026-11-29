"""Fixtures compartidas: BD SQLite en memoria, cliente HTTP y usuarios por rol."""
import os
import tempfile

# Configuración de test ANTES de importar la app.
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["SCHEDULER_ENABLED"] = "false"
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["EMAIL_BACKEND"] = "console"
os.environ["ENVIRONMENT"] = "test"
os.environ["STORAGE_PATH"] = tempfile.mkdtemp(prefix="postgrado-test-")

from datetime import date  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

import models  # noqa: E402,F401
from database import Base, get_db  # noqa: E402
from main import app  # noqa: E402
from models.carrera import Carrera  # noqa: E402
from models.cohorte import Cohorte  # noqa: E402
from models.usuario import Usuario  # noqa: E402
from security import create_access_token, get_password_hash  # noqa: E402

engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# bcrypt cost 12 es lento: se hashea una sola vez para todos los tests.
PASSWORD = "Clave1234!"
HASH = get_password_hash(PASSWORD)

PDF_MINIMO = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


@pytest.fixture()
def db():
    Base.metadata.create_all(engine)
    sesion = TestingSession()
    try:
        yield sesion
    finally:
        sesion.close()
        Base.metadata.drop_all(engine)


@pytest.fixture()
def client(db):
    def _get_db():
        yield db

    app.dependency_overrides[get_db] = _get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _usuario(db, email: str, rol: str, nombre: str) -> Usuario:
    u = Usuario(email=email, password_hash=HASH, nombre=nombre, rol=rol)
    db.add(u)
    db.commit()
    return u


@pytest.fixture()
def coordinador(db):
    return _usuario(db, "coord@test.com", "COORDINADOR", "Coordinadora")


@pytest.fixture()
def docente(db):
    return _usuario(db, "docente@test.com", "DOCENTE", "Docente Uno")


@pytest.fixture()
def otro_docente(db):
    return _usuario(db, "docente2@test.com", "DOCENTE", "Docente Dos")


@pytest.fixture()
def cpr(db):
    return _usuario(db, "cpr@test.com", "CPR", "Comisión")


def auth(usuario: Usuario) -> dict[str, str]:
    token = create_access_token(usuario.id, usuario.rol, usuario.nombre)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def catalogo(db):
    """Cohorte con inscripción abierta y una carrera de cada tipo."""
    cohorte = Cohorte(
        id="coh-2026", anio=2026, nombre="Cohorte 2026", inscripcion_abierta=True,
        fecha_inicio=date(2026, 4, 1), numero=1, ultimo_secuencial=0,
    )
    db.add(cohorte)
    carreras = {
        "ESP": Carrera(id="car-esp", nombre="Especialización X", tipo="ESPECIALIZACION", duracion_dias=730),
        "MAE": Carrera(id="car-mae", nombre="Maestría X", tipo="MAESTRIA", duracion_dias=1095),
        "DOC": Carrera(id="car-doc", nombre="Doctorado X", tipo="DOCTORADO", duracion_dias=1825),
    }
    db.add_all(carreras.values())
    db.commit()
    return {"cohorte": cohorte, "carreras": carreras}


def datos_inscripcion(**override) -> dict:
    datos = {
        "nombre": "Ana",
        "apellido": "Pérez",
        "nacionalidad": "Argentina",
        "tipoDocumento": "DNI",
        "numeroDocumento": "30456789",
        "telefonoMovil": "+54 221 4567890",
        "telefonoFijo": "",
        "emailPrincipal": "ana@example.com",
        "emailAlternativo": "ana.alt@example.com",
        "direccion": "Calle 1 Nro 100",
        "ciudad": "La Plata",
        "provincia": "Buenos Aires",
        "pais": "Argentina",
        "tituloGrado": "Ingeniería en Sistemas",
        "tituloPosgrado": "",
        "carreras": ["car-esp"],
        "medioConocimiento": "Sitio web de la UTN",
        "motivacion": "Quiero especializarme para mejorar mi práctica profesional en sistemas.",
        "solicitaBeca": False,
        "porcentajeBeca": "",
    }
    datos.update(override)
    return datos


def crear_alumno(db, catalogo, dni: str = "40111222", email: str | None = None, con_tf: bool = True):
    """Legajo ACTIVO (Especialización) con su usuario ALUMNO y, opcionalmente, su TFI."""
    from models.legajo import Legajo
    from models.trabajo_final import TrabajoFinal

    email = email or f"alumno{dni}@example.com"
    legajo = Legajo(
        cohorte_id=catalogo["cohorte"].id,
        carrera_id="car-esp",
        dni=dni,
        apellido="Gómez",
        nombre="Valeria",
        email=email,
        estado="ACTIVO",
        numero_legajo=f"26-001-{dni[-3:]}",
        token_aspirante=f"tok-{dni}",
    )
    db.add(legajo)
    db.flush()
    if con_tf:
        db.add(TrabajoFinal(legajo_id=legajo.id, tipo="TFI", titulo="Calidad de datos académicos"))
    usuario = Usuario(
        email=email, password_hash=HASH, nombre="Valeria Gómez", rol="ALUMNO", legajo_id=legajo.id
    )
    db.add(usuario)
    db.commit()
    return usuario


@pytest.fixture()
def alumno(db, catalogo):
    return crear_alumno(db, catalogo)


@pytest.fixture()
def emails_enviados(monkeypatch):
    """Activa EMAIL_BACKEND=smtp con un SMTP falso y devuelve los emails enviados."""
    from config import settings
    from services import email_service

    enviados: list[dict] = []
    monkeypatch.setattr(settings, "EMAIL_BACKEND", "smtp")
    monkeypatch.setattr(
        email_service,
        "_enviar_smtp",
        lambda destinatario, asunto, cuerpo: enviados.append(
            {"para": destinatario, "asunto": asunto, "cuerpo": cuerpo}
        ),
    )
    return enviados
