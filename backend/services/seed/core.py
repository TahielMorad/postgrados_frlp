"""Semilla del módulo Core: carreras, cohortes, usuarios y legajos.

Basado en docs/SEED_DATA.json, más estudiantes de las cohortes 2024 y 2025
para que el dashboard y el semáforo tengan casos representativos.
"""
import logging
import secrets
from datetime import date, datetime

from sqlalchemy.orm import Session

from config import settings
from models.auditoria import AuditoriaLegajo
from models.carrera import Carrera
from models.cohorte import Cohorte
from models.enums import DURACION_DIAS_POR_TIPO, EstadoLegajo
from models.legajo import Legajo
from models.usuario import Usuario
from security import get_password_hash
from services.legajo_workflow import generar_numero_seguimiento

logger = logging.getLogger(__name__)

# Estados previos a la aprobación: todavía no tienen número de legajo (RF-CORE-003).
ESTADOS_SIN_NUMERO = tuple(
    e.value
    for e in (
        EstadoLegajo.BORRADOR,
        EstadoLegajo.PENDIENTE,
        EstadoLegajo.EN_REVISION,
        EstadoLegajo.OBSERVADO,
        EstadoLegajo.RECHAZADO,
    )
)

COHORTE_2024 = "c1a2b3c4-0001-0000-0000-000000000001"
COHORTE_2025 = "c1a2b3c4-0001-0000-0000-000000000002"
COHORTE_2026 = "c1a2b3c4-0001-0000-0000-000000000003"

ESP = "carrera-esp-sistemas-informacion"
MAE = "carrera-mae-tecnologia-informatica"
DOC = "carrera-doc-ciencias-informaticas"

CARRERAS = [
    (ESP, "Especialización en Sistemas de Información", "ESPECIALIZACION"),
    (MAE, "Maestría en Tecnología Informática", "MAESTRIA"),
    (DOC, "Doctorado en Ciencias Informáticas", "DOCTORADO"),
]

COHORTES = [
    (COHORTE_2024, 2024, "Cohorte 2024", False, date(2024, 3, 15)),
    (COHORTE_2025, 2025, "Cohorte 2025", False, date(2025, 3, 20)),
    (COHORTE_2026, 2026, "Cohorte 2026", True, date(2026, 4, 1)),
]

TIPO_POR_TEXTO = {
    "especializacion": "ESPECIALIZACION",
    "maestria": "MAESTRIA",
    "doctorado": "DOCTORADO",
}

MOTIVACION = (
    "Quiero profundizar mis conocimientos para aplicarlos en mi trabajo profesional "
    "y aportar a la mejora de los procesos de mi organización."
)

# (id, dni, apellido, nombre, email, carrera, estado, numero_legajo, beca, ciudad, titulo)
LEGAJOS_2026 = [
    ("leg-2026-001", "28456789", "Rodríguez", "Ana Laura", "ana.rodriguez@gmail.com", ESP, "ACTIVO", "26-001-001", None, "La Plata", "Ingeniería en Sistemas de Información"),
    ("leg-2026-002", "32567891", "Fernández", "Martín Alejandro", "m.fernandez.dev@outlook.com", MAE, "EN_REVISION", None, "30%", "Berisso", "Licenciatura en Sistemas"),
    ("leg-2026-003", "35123456", "López", "Sofía Valentina", "sofia.lopez.ingenieria@gmail.com", ESP, "PENDIENTE", None, None, "Buenos Aires", "Ingeniería Industrial"),
    ("leg-2026-004", "29876543", "García", "Roberto Carlos", "roberto.garcia@empresa.com.ar", ESP, "OBSERVADO", None, None, "La Plata", "Ingeniería en Sistemas de Información"),
    ("leg-2026-005", "33210987", "Martínez", "Lucía Beatriz", "lucia.martinez.it@hotmail.com", DOC, "PENDIENTE", None, "100%", "La Plata", "Licenciatura en Informática"),
    ("leg-2026-006", "31654321", "Sánchez", "Diego Hernán", "dsanchez@consultora.com.ar", ESP, "BORRADOR", None, None, "La Plata", "Ingeniería en Electrónica"),
    ("leg-2026-007", "34789012", "Torres", "Carolina Andrea", "caro.torres.sistemas@gmail.com", MAE, "ACTIVO", "26-001-002", "30%", "La Plata", "Ingeniería en Sistemas de Información"),
    ("leg-2026-008", "27345678", "Romero", "Pablo Andrés", "pablo.romero.lic@yahoo.com.ar", DOC, "EN_REVISION", None, "100%", "Ensenada", "Licenciatura en Matemática"),
    ("leg-2026-009", "36012345", "Gómez", "Valeria Inés", "valeria.gomez.eng@protonmail.com", ESP, "ACTIVO", "26-001-003", None, "La Plata", "Ingeniería en Sistemas de Información"),
    ("leg-2026-010", "30987654", "Herrera", "Gonzalo Sebastián", "g.herrera.devops@gmail.com", ESP, "PENDIENTE", None, None, "Berisso", "Analista de Sistemas"),
]

# Cohortes anteriores: (id, cohorte, dni, apellido, nombre, carrera, estado, numero, extra)
LEGAJOS_ANTERIORES = [
    ("leg-2024-001", COHORTE_2024, "25111222", "Acosta", "Juan Ignacio", ESP, "GRADUADO", "24-001-001", {"fecha_graduacion": date(2026, 3, 10)}),
    ("leg-2024-002", COHORTE_2024, "25222333", "Benítez", "María José", ESP, "GRADUADO", "24-001-002", {"fecha_graduacion": date(2026, 5, 20)}),
    ("leg-2024-003", COHORTE_2024, "25333444", "Castro", "Lucas Martín", ESP, "ACTIVO", "24-001-003", {}),
    ("leg-2024-004", COHORTE_2024, "25444555", "Domínguez", "Paula Andrea", ESP, "BAJA", "24-001-004", {"fecha_baja": date(2025, 6, 1)}),
    ("leg-2024-005", COHORTE_2024, "25555666", "Espinoza", "Federico", MAE, "ACTIVO", "24-001-005", {}),
    ("leg-2024-006", COHORTE_2024, "25666777", "Flores", "Camila", MAE, "GRADUADO", "24-001-006", {"fecha_graduacion": date(2026, 9, 15)}),
    ("leg-2024-007", COHORTE_2024, "25777888", "Giménez", "Tomás", DOC, "ACTIVO", "24-001-007", {}),
    ("leg-2025-001", COHORTE_2025, "26111222", "Herrero", "Julieta", ESP, "ACTIVO", "25-001-001", {}),
    ("leg-2025-002", COHORTE_2025, "26222333", "Ibarra", "Nicolás", ESP, "ACTIVO", "25-001-002", {}),
    ("leg-2025-003", COHORTE_2025, "26333444", "Juárez", "Martina", ESP, "BAJA", "25-001-003", {"fecha_baja": date(2025, 11, 3)}),
    ("leg-2025-004", COHORTE_2025, "26444555", "Krause", "Ezequiel", ESP, "ACTIVO", "25-001-004", {}),
    ("leg-2025-005", COHORTE_2025, "26555666", "Ledesma", "Rocío", MAE, "ACTIVO", "25-001-005", {}),
    ("leg-2025-006", COHORTE_2025, "26666777", "Molina", "Agustín", MAE, "ACTIVO", "25-001-006", {}),
    ("leg-2025-007", COHORTE_2025, "26777888", "Navarro", "Sofía", DOC, "ACTIVO", "25-001-007", {}),
]

NUMEROS_SEMILLA = {fila[7] for fila in LEGAJOS_2026 + LEGAJOS_ANTERIORES if fila[7]}

DOCENTES = [
    ("docente@fenix.test", "Carlos Pérez"),
    ("m.diaz@frlp.utn.edu.ar", "Ing. Marcelo Díaz"),
    ("l.jimenez@frlp.utn.edu.ar", "Esp. Laura Jiménez"),
]


def legajo_por_dni(db: Session, dni: str, cohorte_id: str) -> Legajo | None:
    return db.query(Legajo).filter(Legajo.dni == dni, Legajo.cohorte_id == cohorte_id).first()


def _ya_cargado(db: Session, lid: str, dni: str, email: str, cohorte_id: str) -> bool:
    """El legajo de la semilla ya existe (por id, DNI o email en la cohorte).

    Revisa todas las claves únicas que la semilla fija, no solo el DNI, para que
    una base cargada con una versión anterior de la semilla no haga fallar el insert.
    """
    if db.get(Legajo, lid):
        return True
    return (
        db.query(Legajo.id)
        .filter(
            Legajo.cohorte_id == cohorte_id,
            (Legajo.dni == dni) | (Legajo.email == email),
        )
        .first()
        is not None
    )


def _numero_libre(db: Session, numero: str | None, cohorte_id: str) -> str | None:
    """Devuelve `numero` si está libre; si otro legajo ya lo usa, el siguiente libre de la cohorte.

    `numero_legajo` es único en toda la tabla. En bases creadas con la semilla de la
    v0.1.0 (o con legajos aprobados desde la app) el número previsto puede estar tomado.
    """
    if numero is None or not db.query(Legajo.id).filter(Legajo.numero_legajo == numero).first():
        return numero
    prefijo = numero.rsplit("-", 1)[0]
    usados = {
        n
        for (n,) in db.query(Legajo.numero_legajo).filter(Legajo.numero_legajo.like(f"{prefijo}-%"))
    } | NUMEROS_SEMILLA  # no robarle el número a otro legajo de la semilla que todavía no se cargó
    secuencial = 1
    while f"{prefijo}-{secuencial:03d}" in usados:
        secuencial += 1
    return f"{prefijo}-{secuencial:03d}"


def _seed_catalogos(db: Session) -> dict[str, Carrera]:
    carreras = {}
    for cid, nombre, tipo in CARRERAS:
        carrera = db.get(Carrera, cid) or db.query(Carrera).filter(Carrera.nombre == nombre).first()
        if not carrera:
            carrera = Carrera(id=cid, nombre=nombre, tipo=tipo, duracion_dias=DURACION_DIAS_POR_TIPO[tipo])
            db.add(carrera)
        carreras[cid] = carrera

    for cid, anio, nombre, abierta, inicio in COHORTES:
        cohorte = db.get(Cohorte, cid)
        if not cohorte:
            db.add(Cohorte(id=cid, anio=anio, nombre=nombre, inscripcion_abierta=abierta, fecha_inicio=inicio, numero=1))
        else:
            cohorte.fecha_inicio = cohorte.fecha_inicio or inicio
            cohorte.numero = cohorte.numero or 1
    db.flush()
    return carreras


def _seed_usuarios(db: Session) -> None:
    usuarios = [
        ("admin@fenix.test", settings.SEED_COORDINADOR_PASSWORD, "María González", "COORDINADOR"),
        ("cpr@fenix.test", settings.SEED_CPR_PASSWORD, "Laura Martínez", "CPR"),
    ] + [(email, settings.SEED_DOCENTE_PASSWORD, nombre, "DOCENTE") for email, nombre in DOCENTES]
    for email, password, nombre, rol in usuarios:
        if not db.query(Usuario.id).filter(Usuario.email == email).first():
            db.add(Usuario(email=email, password_hash=get_password_hash(password), nombre=nombre, rol=rol))
    db.flush()


def _nuevo_legajo(carreras: dict[str, Carrera], **campos) -> Legajo:
    carrera = carreras[campos.pop("carrera")]
    return Legajo(
        carrera_id=carrera.id,
        carrera_elegida=carrera.nombre,
        tipo_carrera=carrera.tipo,
        token_aspirante=secrets.token_urlsafe(32),
        numero_seguimiento=f"PRE-{campos.pop('anio')}-{secrets.token_hex(3).upper()}",
        tipo_documento="DNI",
        nacionalidad="Argentina",
        provincia="Buenos Aires",
        pais="Argentina",
        domicilio="Calle 7 Nro. 1234",
        telefono_movil="+54 221 4567890",
        medio_conocimiento="Sitio web de la UTN",
        motivacion=MOTIVACION,
        **campos,
    )


def _seed_legajos(db: Session, carreras: dict[str, Carrera]) -> int:
    creados = 0
    for lid, dni, ape, nom, email, carrera, estado, numero, beca, ciudad, titulo in LEGAJOS_2026:
        if _ya_cargado(db, lid, dni, email, COHORTE_2026):
            continue
        matriculado = estado == "ACTIVO"
        legajo = _nuevo_legajo(
            carreras,
            id=lid,
            anio=2026,
            carrera=carrera,
            cohorte_id=COHORTE_2026,
            dni=dni,
            apellido=ape,
            nombre=nom,
            email=email,
            email_alternativo=f"alt.{email}",
            ciudad=ciudad,
            titulo_grado=titulo,
            solicita_beca=beca is not None,
            tipo_beca=beca,
            estado=estado,
            numero_legajo=_numero_libre(db, numero, COHORTE_2026),
            fecha_inscripcion=datetime(2026, 3, 1, 10, 0),
            fecha_envio=None if estado == "BORRADOR" else datetime(2026, 3, 2, 10, 0),
            fecha_completado=datetime(2026, 3, 20, 10, 0) if matriculado else None,
            fecha_inicio_cursada=date(2026, 4, 1) if matriculado else None,
        )
        db.add(legajo)
        db.flush()  # la sesión no hace autoflush: el próximo _numero_libre tiene que verlo
        if estado == "OBSERVADO":
            db.add(
                AuditoriaLegajo(
                    legajo_id=lid,
                    estado_anterior="EN_REVISION",
                    estado_nuevo="OBSERVADO",
                    comentario="Falta copia del título",
                    usuario_email="admin@fenix.test",
                )
            )
        creados += 1

    for lid, cohorte_id, dni, ape, nom, carrera, estado, numero, extra in LEGAJOS_ANTERIORES:
        email = (
            f"{nom.split()[0].lower()}.{ape.lower()}@example.com".replace("á", "a")
            .replace("é", "e")
            .replace("í", "i")
            .replace("ó", "o")
            .replace("ú", "u")
        )
        if _ya_cargado(db, lid, dni, email, cohorte_id):
            continue
        anio = 2024 if cohorte_id == COHORTE_2024 else 2025
        inicio = date(2024, 3, 15) if anio == 2024 else date(2025, 3, 20)
        db.add(
            _nuevo_legajo(
                carreras,
                id=lid,
                anio=anio,
                carrera=carrera,
                cohorte_id=cohorte_id,
                dni=dni,
                apellido=ape,
                nombre=nom,
                email=email,
                ciudad="La Plata",
                titulo_grado="Ingeniería en Sistemas de Información",
                solicita_beca=False,
                estado=estado,
                numero_legajo=_numero_libre(db, numero, cohorte_id),
                fecha_inscripcion=datetime(anio - 1, 12, 1, 10, 0),
                fecha_envio=datetime(anio - 1, 12, 2, 10, 0),
                fecha_completado=datetime(anio, 3, 1, 10, 0),
                fecha_inicio_cursada=inicio,
                **extra,
            )
        )
        db.flush()
        creados += 1
    db.flush()
    return creados


def _backfill(db: Session, carreras: dict[str, Carrera]) -> None:
    """Completa datos de bases creadas con la versión 0.1.0."""
    por_nombre = {c.nombre: c for c in carreras.values()}
    por_tipo = {c.tipo: c for c in carreras.values()}
    for legajo in db.query(Legajo).filter(Legajo.carrera_id.is_(None)).all():
        carrera = por_nombre.get(legajo.carrera_elegida or "")
        if not carrera and legajo.tipo_carrera:
            texto = legajo.tipo_carrera.lower().replace("í", "i").replace("ó", "o")
            carrera = por_tipo.get(TIPO_POR_TEXTO.get(texto, legajo.tipo_carrera.upper()))
        if carrera:
            legajo.carrera_id = carrera.id
            legajo.tipo_carrera = carrera.tipo
            legajo.carrera_elegida = legajo.carrera_elegida or carrera.nombre
    for legajo in db.query(Legajo).filter(Legajo.token_aspirante.is_(None)).all():
        legajo.token_aspirante = secrets.token_urlsafe(32)
    for legajo in db.query(Legajo).filter(Legajo.numero_seguimiento.is_(None)).all():
        anio = (legajo.fecha_inscripcion or datetime.now()).year
        legajo.numero_seguimiento = generar_numero_seguimiento(db, anio)
        db.flush()  # sin autoflush, el próximo chequeo de unicidad no lo vería
    # El número de legajo se genera al aprobar (RF-CORE-003, En Revisión → Completado).
    # La semilla de la v0.1.0 se lo dio a legajos que todavía no estaban aprobados:
    # se quita para que lo reciban recién cuando el coordinador los apruebe.
    for legajo in db.query(Legajo).filter(
        Legajo.numero_legajo.isnot(None), Legajo.estado.in_(ESTADOS_SIN_NUMERO)
    ):
        logger.info(
            "Seed: se quita el número %s del legajo %s (estado %s, todavía no aprobado)",
            legajo.numero_legajo,
            legajo.id,
            legajo.estado,
        )
        legajo.numero_legajo = None
    db.flush()
    # Secuenciales de numeración: el máximo ya usado en cada cohorte. Toma también el valor
    # guardado, así un número quitado arriba no se le reasigna a otro estudiante.
    for cohorte in db.query(Cohorte).all():
        maximo = cohorte.ultimo_secuencial or 0
        for (numero,) in db.query(Legajo.numero_legajo).filter(
            Legajo.cohorte_id == cohorte.id, Legajo.numero_legajo.isnot(None)
        ):
            sufijo = numero.rsplit("-", 1)[-1]
            if sufijo.isdigit():
                maximo = max(maximo, int(sufijo))
        cohorte.ultimo_secuencial = maximo
    db.flush()


# Alumna de demo: Ana Laura Rodríguez (ACTIVO, Especialización, cohorte 2026).
ALUMNO_SEMILLA = ("alumno@fenix.test", "28456789")


def _seed_alumno(db: Session) -> None:
    """Usuario ALUMNO de demo vinculado a un legajo activo.

    Se busca el legajo por DNI y no por id: en bases cargadas con versiones
    anteriores de la semilla el legajo tiene otro id.
    """
    email, dni = ALUMNO_SEMILLA
    legajo = legajo_por_dni(db, dni, COHORTE_2026)
    if not legajo or db.query(Usuario.id).filter(
        (Usuario.email == email) | (Usuario.legajo_id == legajo.id)
    ).first():
        return
    db.add(
        Usuario(
            email=email,
            password_hash=get_password_hash(settings.SEED_ALUMNO_PASSWORD),
            nombre=f"{legajo.nombre} {legajo.apellido}",
            rol="ALUMNO",
            legajo_id=legajo.id,
        )
    )
    db.flush()


def seed(db: Session) -> int:
    carreras = _seed_catalogos(db)
    _seed_usuarios(db)
    creados = _seed_legajos(db, carreras)
    _backfill(db, carreras)
    _seed_alumno(db)
    return creados
