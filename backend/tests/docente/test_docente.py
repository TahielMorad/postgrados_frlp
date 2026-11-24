"""MOD-B: RF-DOC-001..004, BR-002/003/007."""
from datetime import date, timedelta
from decimal import Decimal

import pytest

from jobs.docente import recordar_actas
from models.legajo import Legajo
from models.notificacion import Notificacion
from models.seminario import Seminario
from services import asistencia_service
from tests.conftest import auth
from utils import hoy


@pytest.fixture()
def seminario(client, db, catalogo, docente, coordinador):
    for i, dni in enumerate(["30000001", "30000002", "30000003"]):
        db.add(
            Legajo(
                id=f"leg-{i}", cohorte_id="coh-2026", carrera_id="car-esp", dni=dni,
                apellido=f"Apellido{i}", nombre="Est", email=f"{dni}@example.com", estado="ACTIVO",
            )
        )
    # Un aspirante pendiente no debe aparecer en la planilla.
    db.add(Legajo(cohorte_id="coh-2026", carrera_id="car-esp", dni="39999999", apellido="Z", nombre="Z",
                  email="z@example.com", estado="PENDIENTE"))
    db.commit()
    body = {
        "nombre": "Metodología", "carreraId": "car-esp", "cohorteId": "coh-2026",
        "docenteId": docente.id, "fechaInicio": "2026-08-01", "fechaFin": "2026-12-01",
        "fechaLimiteActas": "2026-12-10",
    }
    r = client.post("/api/v1/seminarios", json=body, headers=auth(coordinador))
    assert r.status_code == 201, r.text
    return db.get(Seminario, r.json()["id"])


def test_coordinador_crea_seminario_con_link_unico(client, seminario, coordinador):
    r = client.get("/api/v1/seminarios", headers=auth(coordinador))
    datos = r.json()[0]
    assert datos["linkAcceso"].endswith(f"/docente/{seminario.token_acceso}")
    assert datos["inscriptos"] == 3


def test_acceso_por_link_unico(client, seminario, docente):
    r = client.post("/api/v1/auth/docente-link", json={"token": seminario.token_acceso})
    assert r.status_code == 200
    assert r.json()["usuario"]["email"] == docente.email
    assert r.json()["seminarioId"] == seminario.id
    assert client.post("/api/v1/auth/docente-link", json={"token": "invalido"}).status_code == 401


def test_regenerar_link_invalida_el_anterior(client, seminario, coordinador):
    anterior = seminario.token_acceso
    client.post(f"/api/v1/seminarios/{seminario.id}/regenerar-link", headers=auth(coordinador))
    assert client.post("/api/v1/auth/docente-link", json={"token": anterior}).status_code == 401


def test_docente_solo_ve_sus_seminarios_br007(client, seminario, docente, otro_docente):
    assert len(client.get("/api/v1/seminarios", headers=auth(docente)).json()) == 1
    assert client.get("/api/v1/seminarios", headers=auth(otro_docente)).json() == []
    r = client.get(f"/api/v1/seminarios/{seminario.id}/planilla", headers=auth(otro_docente))
    assert r.status_code == 403


def test_registrar_clase_todos_ausentes_por_defecto(client, seminario, docente):
    r = client.post(f"/api/v1/seminarios/{seminario.id}/clases", json={}, headers=auth(docente))
    assert r.status_code == 201
    assert r.json()["fecha"] == hoy().isoformat()
    planilla = client.get(f"/api/v1/seminarios/{seminario.id}/planilla", headers=auth(docente)).json()
    assert len(planilla["estudiantes"]) == 3
    assert all(not any(e["asistencias"].values()) for e in planilla["estudiantes"])
    assert all(e["porcentaje"] == 0 for e in planilla["estudiantes"])


def test_fecha_de_clase_editable(client, seminario, docente):
    clase = client.post(f"/api/v1/seminarios/{seminario.id}/clases", json={}, headers=auth(docente)).json()
    r = client.patch(f"/api/v1/clases/{clase['id']}", json={"fecha": "2026-09-01"}, headers=auth(docente))
    assert r.json()["fecha"] == "2026-09-01"


def test_autosave_y_porcentaje_70(client, seminario, docente):
    """10 clases dictadas y 7 asistencias => 70%."""
    clases = []
    for i in range(10):
        fecha = (hoy() - timedelta(days=10 - i)).isoformat()
        clases.append(
            client.post(f"/api/v1/seminarios/{seminario.id}/clases", json={"fecha": fecha}, headers=auth(docente)).json()
        )
    ultimo = None
    for clase in clases[:7]:
        ultimo = client.put(
            f"/api/v1/clases/{clase['id']}/asistencias/leg-0", json={"presente": True}, headers=auth(docente)
        )
        assert ultimo.status_code == 200
    assert ultimo.json()["porcentaje"] == 70.0
    assert ultimo.json()["clasesDictadas"] == 10


def test_clases_futuras_no_cuentan_como_dictadas(client, seminario, docente):
    client.post(f"/api/v1/seminarios/{seminario.id}/clases", json={"fecha": hoy().isoformat()}, headers=auth(docente))
    futura = (hoy() + timedelta(days=7)).isoformat()
    client.post(f"/api/v1/seminarios/{seminario.id}/clases", json={"fecha": futura}, headers=auth(docente))
    planilla = client.get(f"/api/v1/seminarios/{seminario.id}/planilla", headers=auth(docente)).json()
    assert planilla["clasesDictadas"] == 1


def _clase_con_presentes(client, seminario, docente, presentes: int, total: int):
    for i in range(total):
        clase = client.post(
            f"/api/v1/seminarios/{seminario.id}/clases",
            json={"fecha": (hoy() - timedelta(days=total - i)).isoformat()},
            headers=auth(docente),
        ).json()
        if i < presentes:
            client.put(f"/api/v1/clases/{clase['id']}/asistencias/leg-0", json={"presente": True}, headers=auth(docente))


def nota(client, seminario, docente, valor):
    return client.put(
        f"/api/v1/seminarios/{seminario.id}/calificaciones/leg-0", json={"nota": valor}, headers=auth(docente)
    )


def test_nota_aprobatoria(client, seminario, docente):
    _clase_con_presentes(client, seminario, docente, 3, 4)  # 75%
    r = nota(client, seminario, docente, 4)
    assert r.json()["estado"] == "APROBADO"


def test_nota_reprobatoria_independiente_de_asistencia(client, seminario, docente):
    _clase_con_presentes(client, seminario, docente, 4, 4)
    assert nota(client, seminario, docente, "3.9").json()["estado"] == "DESAPROBADO"


def test_nota_buena_pero_asistencia_insuficiente(client, seminario, docente):
    _clase_con_presentes(client, seminario, docente, 2, 4)  # 50%
    r = nota(client, seminario, docente, 8)
    assert r.json()["estado"] == "DESAPROBADO"
    assert r.json()["motivo"] == "Asistencia menor al 75%"


@pytest.mark.parametrize("valor", ["11", "0", "abc", "7.55", -1, "", None])
def test_validacion_de_rango(client, seminario, docente, valor):
    r = nota(client, seminario, docente, valor)
    if valor in ("", None):
        assert r.status_code == 200 and r.json()["nota"] is None  # borrar nota
    else:
        assert r.status_code == 422
        assert "entre 1 y 10" in r.json()["detail"]


@pytest.mark.parametrize("valor,esperado", [("7", Decimal("7.0")), ("7,5", Decimal("7.5")), (10, Decimal("10.0")), ("1", Decimal("1.0"))])
def test_validar_nota_valores_validos(valor, esperado):
    assert asistencia_service.validar_nota(valor) == esperado


def test_calcular_estado_reglas_br003():
    assert asistencia_service.calcular_estado(None, 100) == "CURSANDO"
    assert asistencia_service.calcular_estado(Decimal("4"), 75.0) == "APROBADO"
    assert asistencia_service.calcular_estado(Decimal("3.9"), 100.0) == "DESAPROBADO"
    assert asistencia_service.calcular_estado(Decimal("9"), 74.9) == "DESAPROBADO"
    assert asistencia_service.calcular_porcentaje(7, 10) == 70.0
    assert asistencia_service.calcular_porcentaje(0, 0) is None


def test_recordatorio_de_actas_48hs(client, db, seminario, docente):
    seminario.fecha_limite_actas = hoy() + timedelta(days=1)
    db.commit()
    assert recordar_actas(db) == {"recordatorios": 1}
    # Una sola vez por día.
    assert recordar_actas(db) == {"recordatorios": 0}
    aviso = db.query(Notificacion).filter(Notificacion.tipo == "RECORDATORIO_ACTAS").one()
    assert aviso.destinatario == docente.email


def test_sin_recordatorio_si_faltan_mas_de_48hs(db, seminario):
    seminario.fecha_limite_actas = hoy() + timedelta(days=5)
    db.commit()
    assert recordar_actas(db) == {"recordatorios": 0}


def test_cpr_no_accede_a_seminarios(client, seminario, cpr):
    assert client.get("/api/v1/seminarios", headers=auth(cpr)).status_code == 403


def test_fechas_invalidas_del_seminario(client, catalogo, coordinador):
    r = client.post(
        "/api/v1/seminarios",
        json={"nombre": "X seminario", "carreraId": "car-esp", "cohorteId": "coh-2026",
              "fechaInicio": "2026-10-01", "fechaFin": str(date(2026, 9, 1))},
        headers=auth(coordinador),
    )
    assert r.status_code == 422
