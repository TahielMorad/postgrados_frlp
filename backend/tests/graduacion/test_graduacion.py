"""MOD-C: RF-GRAD-001/002, BR-004/008."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from jobs.core import graduar_estudiantes
from jobs.graduacion import recalcular_semaforo
from models.inscripcion_seminario import InscripcionSeminario
from models.legajo import Legajo
from models.notificacion import Notificacion
from models.seminario import Seminario
from models.trabajo_final import TrabajoFinal
from services.semaforo_service import DatosSemaforo, calcular_nivel
from tests.conftest import auth
from utils import hoy


def estudiante(db, carrera="car-esp", dias=0, estado="ACTIVO", dni="30000001") -> Legajo:
    legajo = Legajo(
        cohorte_id="coh-2026", carrera_id=carrera, dni=dni, apellido="Est", nombre="Uno",
        email=f"{dni}@example.com", estado=estado, fecha_inicio_cursada=hoy() - timedelta(days=dias),
    )
    db.add(legajo)
    db.commit()
    return legajo


def adeudar_seminario(db, legajo):
    s = Seminario(nombre="S", carrera_id=legajo.carrera_id, cohorte_id="coh-2026", token_acceso=f"t-{legajo.id}",
                  fecha_inicio=hoy() - timedelta(days=200), fecha_fin=hoy() - timedelta(days=100))
    db.add(s)
    db.flush()
    db.add(InscripcionSeminario(seminario_id=s.id, legajo_id=legajo.id, nota=Decimal("2"), estado="DESAPROBADO"))
    db.commit()


# ── Reglas puras de la tabla del SRS ──────────────────────────────────────

@pytest.mark.parametrize(
    "tipo,dias,dur,kw,esperado",
    [
        ("ESPECIALIZACION", 300, 730, {}, None),
        ("ESPECIALIZACION", 400, 730, {}, "AMARILLO"),  # >50% sin TFI
        ("ESPECIALIZACION", 400, 730, {"tiene_trabajo_final": True}, None),
        ("ESPECIALIZACION", 560, 730, {"seminarios_adeudados": 1, "tiene_trabajo_final": True}, "ROJO"),  # >75%
        ("ESPECIALIZACION", 540, 730, {"seminarios_adeudados": 1, "tiene_trabajo_final": True}, None),  # 73.9%
        ("MAESTRIA", 560, 1095, {}, "AMARILLO"),  # >50% sin director
        ("MAESTRIA", 560, 1095, {"tiene_director": True}, None),
        ("MAESTRIA", 900, 1095, {"seminarios_adeudados": 2, "tiene_director": True}, "ROJO"),  # >80%
        ("MAESTRIA", 870, 1095, {"seminarios_adeudados": 2, "tiene_director": True}, None),  # 79.5%
        ("DOCTORADO", 750, 1825, {}, "AMARILLO"),  # >40% sin avance
        ("DOCTORADO", 750, 1825, {"tiene_avance": True}, None),
        ("DOCTORADO", 1300, 1825, {"tiene_avance": True}, "ROJO"),  # >70% sin fecha CPR
        ("DOCTORADO", 1300, 1825, {"tiene_avance": True, "tiene_fecha_cpr": True}, None),
    ],
)
def test_reglas_de_semaforizacion(tipo, dias, dur, kw, esperado):
    assert calcular_nivel(DatosSemaforo(tipo, dias, dur, **kw)) == esperado


# ── Recálculo diario ──────────────────────────────────────────────────────

def test_cambio_a_rojo_dispara_alerta(client, db, catalogo, coordinador):
    legajo = estudiante(db, dias=600)
    db.add(TrabajoFinal(legajo_id=legajo.id, tipo="TFI", titulo="Mi TFI de prueba"))
    db.commit()
    adeudar_seminario(db, legajo)

    resultado = recalcular_semaforo(db)
    db.commit()
    assert resultado["nuevosRojos"] == 1
    db.refresh(legajo)
    assert legajo.semaforo == "ROJO"
    assert legajo.estado == "EN_RIESGO"
    alerta = db.query(Notificacion).filter(Notificacion.tipo == "SEMAFORO_ROJO").one()
    assert alerta.destinatario == coordinador.email
    # Aparece en el dashboard de alertas del coordinador.
    alertas = client.get("/api/v1/semaforo/alertas", headers=auth(coordinador)).json()
    assert alertas[0]["id"] == legajo.id and alertas[0]["seminariosAdeudados"] == 1


def test_el_sistema_nunca_asigna_verde(db, catalogo):
    legajo = estudiante(db, dias=400)
    recalcular_semaforo(db)
    assert legajo.semaforo == "AMARILLO"
    # Aunque el riesgo desaparezca (registra TFI), el sistema no vuelve a VERDE.
    db.add(TrabajoFinal(legajo_id=legajo.id, tipo="TFI", titulo="TFI registrado"))
    db.commit()
    db.refresh(legajo)
    recalcular_semaforo(db)
    assert legajo.semaforo == "AMARILLO"


def test_solo_coordinador_asigna_verde_br008(client, db, catalogo, coordinador, cpr):
    legajo = estudiante(db, dias=400)
    recalcular_semaforo(db)
    db.commit()
    url = f"/api/v1/semaforo/{legajo.id}/verde"
    assert client.patch(url, json={}, headers=auth(cpr)).status_code == 403
    r = client.patch(url, json={"comentario": "Hablé con el estudiante"}, headers=auth(coordinador))
    assert r.status_code == 200 and r.json()["semaforo"] == "VERDE"
    # El verde manual se respeta mientras el riesgo no empeore...
    recalcular_semaforo(db)
    db.refresh(legajo)
    assert legajo.semaforo == "VERDE"


def test_verde_manual_se_pierde_si_el_riesgo_empeora(client, db, catalogo, coordinador):
    legajo = estudiante(db, dias=400)
    recalcular_semaforo(db)
    client.patch(f"/api/v1/semaforo/{legajo.id}/verde", json={}, headers=auth(coordinador))
    db.add(TrabajoFinal(legajo_id=legajo.id, tipo="TFI", titulo="TFI registrado"))
    legajo.fecha_inicio_cursada = hoy() - timedelta(days=600)
    db.commit()
    adeudar_seminario(db, legajo)
    db.refresh(legajo)
    recalcular_semaforo(db)
    assert legajo.semaforo == "ROJO"


def test_verde_normaliza_estudiante_en_riesgo(client, db, catalogo, coordinador):
    legajo = estudiante(db, dias=10, estado="EN_RIESGO")
    legajo.semaforo = "ROJO"
    db.commit()
    r = client.patch(f"/api/v1/semaforo/{legajo.id}/verde", json={}, headers=auth(coordinador))
    assert r.json() == {"id": legajo.id, "semaforo": "VERDE", "estado": "ACTIVO"}


# ── Trabajo final (solo CPR) ──────────────────────────────────────────────

def tf_body(legajo_id, **kw):
    datos = {"legajoId": legajo_id, "tipo": "TFI", "titulo": "Gobierno de datos en PyMEs",
             "director": "Dra. Directora", "codirector": None}
    datos.update(kw)
    return datos


def test_solo_cpr_crea_trabajo_final_br004(client, db, catalogo, coordinador, cpr):
    legajo = estudiante(db)
    assert client.post("/api/v1/trabajos-finales", json=tf_body(legajo.id), headers=auth(coordinador)).status_code == 403
    r = client.post("/api/v1/trabajos-finales", json=tf_body(legajo.id), headers=auth(cpr))
    assert r.status_code == 201, r.text
    # El coordinador puede consultar, pero no modificar.
    assert len(client.get("/api/v1/trabajos-finales", headers=auth(coordinador)).json()) == 1
    tf_id = r.json()["id"]
    r = client.put(f"/api/v1/trabajos-finales/{tf_id}", json=tf_body(legajo.id), headers=auth(coordinador))
    assert r.status_code == 403


def test_tipo_de_trabajo_segun_carrera(client, db, catalogo, cpr):
    legajo = estudiante(db, carrera="car-mae")
    r = client.post("/api/v1/trabajos-finales", json=tf_body(legajo.id, tipo="TFI"), headers=auth(cpr))
    assert r.status_code == 422 and "TESIS" in r.json()["detail"]


def test_fecha_cpr_requiere_resolucion(client, db, catalogo, cpr):
    legajo = estudiante(db)
    r = client.post(
        "/api/v1/trabajos-finales", json=tf_body(legajo.id, fechaAprobacionCpr="2026-10-01"), headers=auth(cpr)
    )
    assert r.status_code == 422


def test_registrar_avance(client, db, catalogo, cpr):
    legajo = estudiante(db, carrera="car-doc")
    tf = client.post("/api/v1/trabajos-finales", json=tf_body(legajo.id, tipo="TESIS"), headers=auth(cpr)).json()
    r = client.post(f"/api/v1/trabajos-finales/{tf['id']}/avances", json={"descripcion": "Capítulo 1"}, headers=auth(cpr))
    assert r.json()["fechaUltimoAvance"] == hoy().isoformat()


def test_graduacion_automatica(db, catalogo):
    legajo = estudiante(db)
    s = Seminario(nombre="S", carrera_id="car-esp", cohorte_id="coh-2026", token_acceso="tk", fecha_fin=date(2026, 1, 1))
    db.add(s)
    db.flush()
    db.add(InscripcionSeminario(seminario_id=s.id, legajo_id=legajo.id, nota=Decimal("9"), estado="APROBADO"))
    db.add(TrabajoFinal(legajo_id=legajo.id, tipo="TFI", titulo="TFI final", fecha_aprobacion_cpr=hoy(),
                        numero_resolucion="CPR-1"))
    db.commit()
    assert graduar_estudiantes(db) == {"graduados": 1}
    db.refresh(legajo)
    assert legajo.estado == "GRADUADO" and legajo.fecha_graduacion == hoy()
