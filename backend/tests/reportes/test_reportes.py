"""MOD-D: RF-REP-001..003."""
from datetime import date, timedelta
from io import BytesIO

from openpyxl import load_workbook

from jobs.reportes import notificar_actas_a_coordinacion, notificar_asistencia_atrasada
from models.clase import Clase
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.notificacion import Notificacion
from models.seminario import Seminario
from services.scheduler import ejecutar_job
from tests.conftest import auth
from utils import hoy


def poblar(db):
    estados = ["ACTIVO", "ACTIVO", "EN_RIESGO", "GRADUADO", "BAJA", "PENDIENTE", "BORRADOR"]
    for i, estado in enumerate(estados):
        db.add(
            Legajo(
                cohorte_id="coh-2026", carrera_id="car-esp", dni=f"3000000{i}", apellido=f"A{i}", nombre="N",
                email=f"{i}@example.com", estado=estado, semaforo="ROJO" if estado == "EN_RIESGO" else "VERDE",
                fecha_inicio_cursada=date(2024, 3, 1) if estado == "GRADUADO" else None,
                fecha_graduacion=date(2026, 3, 1) if estado == "GRADUADO" else None,
            )
        )
    db.commit()


def test_dashboard_metricas(client, db, catalogo, coordinador):
    poblar(db)
    r = client.get("/api/v1/reportes/dashboard", headers=auth(coordinador))
    assert r.status_code == 200
    body = r.json()
    cohorte = body["cohortes"][0]
    assert cohorte["inscriptos"] == 6  # sin contar el borrador
    assert cohorte["matriculados"] == 5
    assert cohorte["retencion"] == 80.0  # 4 de 5
    assert cohorte["desgranamiento"] == 20.0  # 1 baja de 5
    assert body["totales"]["enRiesgo"] == 1
    assert body["totales"]["tiempoPromedioGraduacionDias"] == (date(2026, 3, 1) - date(2024, 3, 1)).days
    assert body["estudiantesEnRiesgo"][0]["nombre"].startswith("A2")


def test_dashboard_solo_coordinacion(client, db, catalogo, docente):
    assert client.get("/api/v1/reportes/dashboard", headers=auth(docente)).status_code == 403


def test_excel_estadisticas_con_metadatos(client, db, catalogo, coordinador):
    poblar(db)
    r = client.get("/api/v1/reportes/dashboard.xlsx", headers=auth(coordinador))
    libro = load_workbook(BytesIO(r.content))
    hoja = libro.worksheets[0]
    assert hoja["A1"].font.bold
    assert hoja.auto_filter.ref
    assert hoja.column_dimensions["A"].width >= len("Cohorte 2026")
    assert "Metadatos" in libro.sheetnames


def _seminario_en_curso(db, docente, inicio_dias=30, actas_en=None):
    s = Seminario(
        nombre="Seminario X", carrera_id="car-esp", cohorte_id="coh-2026", docente_id=docente.id,
        token_acceso="tok", fecha_inicio=hoy() - timedelta(days=inicio_dias), fecha_fin=hoy() + timedelta(days=30),
        fecha_limite_actas=(hoy() + timedelta(days=actas_en)) if actas_en is not None else None,
    )
    db.add(s)
    db.commit()
    return s


def test_docente_sin_cargar_asistencia_mas_de_2_semanas(db, catalogo, docente, coordinador):
    s = _seminario_en_curso(db, docente)
    db.add(Clase(seminario_id=s.id, fecha=hoy() - timedelta(days=20)))
    db.commit()
    assert notificar_asistencia_atrasada(db) == {"seminariosAtrasados": 1}
    assert notificar_asistencia_atrasada(db) == {"seminariosAtrasados": 0}  # una vez por semana
    tipos = {n.tipo for n in db.query(Notificacion)}
    assert {"ASISTENCIA_ATRASADA", "ASISTENCIA_ATRASADA_DOCENTE"} <= tipos


def test_seminario_al_dia_no_notifica(db, catalogo, docente, coordinador):
    s = _seminario_en_curso(db, docente)
    db.add(Clase(seminario_id=s.id, fecha=hoy() - timedelta(days=3)))
    db.commit()
    assert notificar_asistencia_atrasada(db) == {"seminariosAtrasados": 0}


def test_actas_proximas_notifica_coordinacion(db, catalogo, docente, coordinador):
    s = _seminario_en_curso(db, docente, actas_en=1)
    legajo = Legajo(cohorte_id="coh-2026", carrera_id="car-esp", dni="30000009", apellido="A", nombre="B",
                    email="b@example.com", estado="ACTIVO")
    db.add(legajo)
    db.flush()
    db.add(InscripcionSeminario(seminario_id=s.id, legajo_id=legajo.id))
    db.commit()
    assert notificar_actas_a_coordinacion(db) == {"actasProximas": 1}


def test_ejecutar_jobs_desde_admin(client, db, catalogo, coordinador):
    r = client.get("/api/v1/sistema/jobs", headers=auth(coordinador))
    nombres = {j["nombre"] for j in r.json()}
    assert {"vencer_reservas", "recalcular_semaforo", "recordar_actas", "notificar_asistencia_atrasada"} <= nombres
    r = client.post("/api/v1/sistema/jobs/recalcular_semaforo/run", headers=auth(coordinador))
    assert r.status_code == 200 and r.json()["resultado"]["evaluados"] == 0
    assert client.post("/api/v1/sistema/jobs/no_existe/run", headers=auth(coordinador)).status_code == 404
    assert ejecutar_job("vencer_reservas", db) == {"vencidos": 0}


def test_clase_con_fecha_futura_no_cuenta_como_asistencia_cargada(db, catalogo, docente, coordinador):
    # RF-REP-003: la última clase dictada fue hace 20 días; una clase registrada a futuro no lo tapa.
    s = _seminario_en_curso(db, docente)
    db.add(Clase(seminario_id=s.id, fecha=hoy() - timedelta(days=20)))
    db.add(Clase(seminario_id=s.id, fecha=hoy() + timedelta(days=10)))
    db.commit()
    assert notificar_asistencia_atrasada(db) == {"seminariosAtrasados": 1}


def _seminario_con_nota_pendiente(db, docente, actas_en):
    s = _seminario_en_curso(db, docente, actas_en=actas_en)
    legajo = Legajo(cohorte_id="coh-2026", carrera_id="car-esp", dni="30000010", apellido="A", nombre="B",
                    email="c@example.com", estado="ACTIVO")
    db.add(legajo)
    db.flush()
    db.add(InscripcionSeminario(seminario_id=s.id, legajo_id=legajo.id))
    db.commit()
    return s


def test_actas_a_48hs_exactas_avisa_al_docente_pero_no_a_coordinacion(db, catalogo, docente, coordinador):
    # RF-DOC-004 dice <=48hs (docente); RF-REP-003 dice <48hs (coordinación).
    from jobs.docente import recordar_actas

    _seminario_con_nota_pendiente(db, docente, actas_en=2)
    assert notificar_actas_a_coordinacion(db) == {"actasProximas": 0}
    assert recordar_actas(db) == {"recordatorios": 1}


def test_cors_expone_content_disposition(client, coordinador):
    from config import settings

    origen = settings.cors_origins_list[0]
    r = client.get(
        "/api/v1/reportes/legajos.xlsx", headers={**auth(coordinador), "Origin": origen}
    )
    assert r.status_code == 200
    assert "content-disposition" in r.headers["access-control-expose-headers"].lower()
