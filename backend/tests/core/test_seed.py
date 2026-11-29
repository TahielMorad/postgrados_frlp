"""La carga inicial es idempotente y convive con bases creadas por versiones anteriores."""
from models.cohorte import Cohorte
from models.legajo import Legajo
from services.seed.core import COHORTE_2026
from services.seed_service import run_seed_data


def _numeros(db) -> list[str]:
    return [n for (n,) in db.query(Legajo.numero_legajo).filter(Legajo.numero_legajo.isnot(None))]


def test_seed_se_puede_correr_varias_veces(db):
    run_seed_data(db)
    db.commit()
    total = db.query(Legajo).count()

    run_seed_data(db)
    db.commit()

    assert db.query(Legajo).count() == total
    numeros = _numeros(db)
    assert len(numeros) == len(set(numeros))


def test_seed_sobre_base_v010_no_choca_con_numero_tomado(db):
    # Estado que deja la semilla de la v0.1.0: Fernández tiene 26-001-002 y Torres no existe.
    db.add(Cohorte(id=COHORTE_2026, anio=2026, nombre="Cohorte 2026", inscripcion_abierta=True))
    db.add(
        Legajo(
            numero_legajo="26-001-002",
            cohorte_id=COHORTE_2026,
            dni="32567891",
            apellido="Fernández",
            nombre="Martín Alejandro",
            email="m.fernandez.dev@outlook.com",
            telefono_movil="+54 221 5678901",
            titulo_grado="Licenciatura en Sistemas",
            carrera_elegida="Maestría en Tecnología Informática",
            solicita_beca=True,
            tipo_beca="30%",
            estado="EN_REVISION",
        )
    )
    db.commit()

    run_seed_data(db)
    db.commit()
    run_seed_data(db)
    db.commit()

    fernandez = db.query(Legajo).filter(Legajo.dni == "32567891").one()
    # En Revisión todavía no fue aprobado: no tiene número (RF-CORE-003); el resto de sus datos no cambia.
    assert fernandez.numero_legajo is None
    assert fernandez.estado == "EN_REVISION"
    assert fernandez.email == "m.fernandez.dev@outlook.com"
    torres = db.query(Legajo).filter(Legajo.dni == "34789012").one()
    assert torres.numero_legajo not in (None, "26-001-002")
    assert torres.numero_legajo.startswith("26-001-")
    numeros = _numeros(db)
    assert len(numeros) == len(set(numeros))
    assert db.query(Legajo).filter(Legajo.cohorte_id == COHORTE_2026).count() == 10


def test_seed_no_deja_numero_en_legajos_sin_aprobar(db):
    run_seed_data(db)
    db.commit()

    from services.seed.core import ESTADOS_SIN_NUMERO

    con_numero = (
        db.query(Legajo)
        .filter(Legajo.estado.in_(ESTADOS_SIN_NUMERO), Legajo.numero_legajo.isnot(None))
        .count()
    )
    assert con_numero == 0


def test_seed_crea_alumna_de_demo_sin_admin(db):
    from models.usuario import Usuario

    run_seed_data(db)
    db.commit()
    run_seed_data(db)  # idempotente
    db.commit()

    alumno = db.query(Usuario).filter(Usuario.email == "alumno@fenix.test").one()
    legajo = db.get(Legajo, alumno.legajo_id)
    assert alumno.rol == "ALUMNO" and legajo.dni == "28456789" and legajo.estado == "ACTIVO"
    assert legajo.trabajo_final is not None  # para la demo de entregas
    assert db.query(Usuario).filter(Usuario.rol == "ADMIN").count() == 0
