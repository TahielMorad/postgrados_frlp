"""RF-CORE-001: formulario de inscripción público."""
import pytest

from models.legajo import Legajo
from models.notificacion import Notificacion
from tests.conftest import datos_inscripcion


def test_inscripcion_exitosa_crea_legajo_borrador_con_seguimiento(client, db, catalogo):
    r = client.post("/api/v1/legajos", json=datos_inscripcion())
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["numeroSeguimiento"].startswith("PRE-2026-")
    assert body["token"]
    legajo = db.get(Legajo, body["id"])
    assert legajo.estado == "BORRADOR"
    assert legajo.carrera_id == "car-esp"
    assert legajo.cohorte_id == "coh-2026"
    assert legajo.nacionalidad == "Argentina"
    assert legajo.email_alternativo == "ana.alt@example.com"


def test_dos_carreras_se_guardan_ambas(client, db, catalogo):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(carreras=["car-esp", "car-mae"]))
    assert r.status_code == 201
    legajo = db.get(Legajo, r.json()["id"])
    assert legajo.carrera_secundaria_id == "car-mae"


def test_mas_de_dos_carreras_se_rechaza(client, catalogo):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(carreras=["car-esp", "car-mae", "car-doc"]))
    assert r.status_code == 422
    assert "como máximo dos carreras" in r.text


def test_dni_duplicado_en_cohorte_activa(client, db, catalogo):
    assert client.post("/api/v1/legajos", json=datos_inscripcion()).status_code == 201
    r = client.post(
        "/api/v1/legajos",
        json=datos_inscripcion(emailPrincipal="otra@example.com", emailAlternativo="otra2@example.com"),
    )
    # Mismo DNI con otro email: mensaje exacto del SRS y no se crea legajo.
    assert r.status_code == 409
    assert r.json()["detail"] == "Ya existe una preinscripción con este DNI para la cohorte actual"
    assert db.query(Legajo).count() == 1


def test_borrador_existente_mismo_email_reenvia_link(client, db, catalogo):
    client.post("/api/v1/legajos", json=datos_inscripcion())
    r = client.post("/api/v1/legajos", json=datos_inscripcion())
    assert r.status_code == 409
    assert "enlace" in r.json()["detail"]
    assert db.query(Notificacion).filter(Notificacion.tipo == "LINK_CONTINUAR").count() == 1


def test_email_duplicado_en_cohorte(client, catalogo):
    client.post("/api/v1/legajos", json=datos_inscripcion())
    r = client.post("/api/v1/legajos", json=datos_inscripcion(numeroDocumento="31111111"))
    assert r.status_code == 409
    assert "email" in r.json()["detail"]


def test_validaciones_de_campos_en_espanol(client, catalogo):
    r = client.post(
        "/api/v1/legajos",
        json=datos_inscripcion(numeroDocumento="12", motivacion="corta", emailPrincipal="no-es-email"),
    )
    assert r.status_code == 422
    campos = {e["campo"]: e["msg"] for e in r.json()["detail"]}
    assert "7 u 8 dígitos" in campos["numeroDocumento"]
    assert "50 caracteres" in campos["motivacion"]
    assert campos["emailPrincipal"] == "Ingresá un correo electrónico válido"


def test_beca_requiere_porcentaje(client, catalogo):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(solicitaBeca=True, porcentajeBeca=""))
    assert r.status_code == 422
    assert "porcentaje de beca" in r.text


def test_inscripcion_cerrada_br009(client, db, catalogo):
    catalogo["cohorte"].inscripcion_abierta = False
    db.commit()
    r = client.post("/api/v1/legajos", json=datos_inscripcion())
    assert r.status_code == 409
    assert "inscripción está cerrado" in r.json()["detail"]


def test_recuperacion_de_borrador_por_email(client, catalogo):
    datos = {"nombre": "Ana", "apellido": "Pérez", "ciudad": "La Plata"}
    r = client.put("/api/v1/inscripciones/borrador", json={"email": "Ana@Example.com", "datos": datos})
    assert r.status_code == 200
    r = client.get("/api/v1/inscripciones/borrador", params={"email": "ana@example.com"})
    assert r.status_code == 200
    assert r.json()["datos"] == datos


def test_borrador_inexistente_404(client, catalogo):
    r = client.get("/api/v1/inscripciones/borrador", params={"email": "nadie@example.com"})
    assert r.status_code == 404


def test_opciones_del_formulario(client, catalogo):
    r = client.get("/api/v1/inscripciones/opciones")
    assert r.status_code == 200
    body = r.json()
    assert len(body["carreras"]) == 3
    assert body["cohorteAbierta"]["id"] == "coh-2026"
    assert "Redes sociales" in body["mediosConocimiento"]


@pytest.mark.parametrize("dni", ["３１２２２３３３", "٣١٢٢٢٣٣٣", "0000001", "00001234"])
def test_dni_no_ascii_o_invalido_se_rechaza(client, db, catalogo, dni):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(numeroDocumento=dni))
    assert r.status_code == 422
    assert db.query(Legajo).count() == 0


def test_dni_con_digitos_unicode_no_esquiva_el_duplicado(client, db, catalogo):
    assert client.post("/api/v1/legajos", json=datos_inscripcion(numeroDocumento="31222333")).status_code == 201
    for dni in ("３１２２２３３３", "٣١٢٢٢٣٣٣"):
        r = client.post(
            "/api/v1/legajos",
            json=datos_inscripcion(numeroDocumento=dni, emailPrincipal="otro@example.com"),
        )
        assert r.status_code == 422
    assert db.query(Legajo).count() == 1


def test_dni_con_cero_a_la_izquierda_se_normaliza_y_detecta_duplicado(client, db, catalogo):
    r = client.post("/api/v1/legajos", json=datos_inscripcion(numeroDocumento="01222333"))
    assert r.status_code == 201
    assert db.query(Legajo).one().dni == "1222333"
    r = client.post(
        "/api/v1/legajos",
        json=datos_inscripcion(numeroDocumento="1222333", emailPrincipal="otro@example.com"),
    )
    assert r.status_code == 409
    assert "DNI" in r.json()["detail"]


def test_pasaporte_sigue_la_misma_regla(client, db, catalogo):
    r = client.post(
        "/api/v1/legajos", json=datos_inscripcion(tipoDocumento="PASAPORTE", numeroDocumento="12345678")
    )
    assert r.status_code == 201
    assert db.query(Legajo).one().dni == "12345678"
