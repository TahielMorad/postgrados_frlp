"""RF-CORE-001: formulario de inscripción público."""
import re

import pytest

from models.borrador import BorradorInscripcion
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


BORRADOR = "/api/v1/inscripciones/borrador"


def _token_del_email(email: dict) -> str:
    return re.search(r"borrador=([\w-]+)", email["cuerpo"]).group(1)


def test_recuperacion_de_borrador_con_el_enlace_del_email(client, catalogo, emails_enviados):
    datos = {"nombre": "Ana", "apellido": "Pérez", "ciudad": "La Plata"}
    r = client.put(BORRADOR, json={"email": "Ana@Example.com", "datos": datos})
    assert r.status_code == 202
    assert r.json()["actualizado"] is False
    assert "token" not in r.text
    # El enlace llega solo al correo del borrador.
    assert [e["para"] for e in emails_enviados] == ["ana@example.com"]
    token = _token_del_email(emails_enviados[0])

    r = client.get(BORRADOR, headers={"X-Borrador-Token": token})
    assert r.status_code == 200
    assert r.json() == {"email": "ana@example.com", "datos": datos}

    # Con el token, los cambios se guardan sin otro email.
    nuevos = {**datos, "ciudad": "Berisso"}
    r = client.put(BORRADOR, json={"email": "ana@example.com", "datos": nuevos}, headers={"X-Borrador-Token": token})
    assert r.status_code == 200
    assert r.json()["actualizado"] is True
    assert client.get(BORRADOR, headers={"X-Borrador-Token": token}).json()["datos"] == nuevos
    assert len(emails_enviados) == 1


def test_borrador_no_se_lee_por_email_sin_token(client, catalogo, emails_enviados):
    client.put(BORRADOR, json={"email": "ana@example.com", "datos": {"nombre": "Ana", "dni": "30456789"}})
    for headers in ({}, {"X-Borrador-Token": "token-inventado"}):
        r = client.get(BORRADOR, params={"email": "ana@example.com"}, headers=headers)
        assert r.status_code == 404
        assert "Ana" not in r.text and "30456789" not in r.text
    # Mismo 404 que para un correo sin borrador: no revela si existe.
    r_inexistente = client.get(BORRADOR, params={"email": "nadie@example.com"})
    assert r_inexistente.status_code == 404
    assert r_inexistente.json() == client.get(BORRADOR, params={"email": "ana@example.com"}).json()


def test_borrador_ajeno_no_se_pisa_sin_token(client, db, catalogo, emails_enviados):
    original = {"nombre": "Ana", "ciudad": "La Plata"}
    client.put(BORRADOR, json={"email": "ana@example.com", "datos": original})
    token = _token_del_email(emails_enviados[0])

    r_nuevo = client.put(BORRADOR, json={"email": "otra@example.com", "datos": {"nombre": "Eva"}})
    for headers in ({}, {"X-Borrador-Token": "token-inventado"}):
        r = client.put(BORRADOR, json={"email": "ana@example.com", "datos": {"nombre": "Intruso"}}, headers=headers)
        # Misma respuesta que al crear un borrador nuevo: no revela si existía.
        assert r.status_code == 202
        assert r.json() == r_nuevo.json()
    assert db.get(BorradorInscripcion, "ana@example.com").datos == original
    # Tampoco sirve el token de otro borrador.
    token_otra = _token_del_email(emails_enviados[1])
    r = client.put(
        BORRADOR,
        json={"email": "ana@example.com", "datos": {"nombre": "Intruso"}},
        headers={"X-Borrador-Token": token_otra},
    )
    assert r.status_code == 202
    db.expire_all()
    assert db.get(BorradorInscripcion, "ana@example.com").datos == original
    assert client.get(BORRADOR, headers={"X-Borrador-Token": token}).json()["datos"] == original


def test_reenvio_del_enlace_del_borrador_limitado(client, catalogo, emails_enviados):
    client.put(BORRADOR, json={"email": "ana@example.com", "datos": {"nombre": "Ana"}})
    for _ in range(3):
        client.put(BORRADOR, json={"email": "ana@example.com", "datos": {"nombre": "Ana"}})
    # El dueño ya tiene el enlace: no se repite el email en los minutos siguientes.
    assert len(emails_enviados) == 1


def test_el_registro_del_email_no_guarda_el_token(client, db, catalogo, emails_enviados):
    client.put(BORRADOR, json={"email": "ana@example.com", "datos": {"nombre": "Ana"}})
    token = _token_del_email(emails_enviados[0])
    registro = db.query(Notificacion).filter(Notificacion.tipo == "LINK_BORRADOR").one()
    assert token not in registro.cuerpo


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


# ── Recuperar el enlace de acceso ──────────────────────────────────────────

RECUPERAR = "/api/v1/inscripciones/recuperar-acceso"


def _legajo_en_estado(client, db, estado: str) -> Legajo:
    r = client.post("/api/v1/legajos", json=datos_inscripcion())
    legajo = db.get(Legajo, r.json()["id"])
    legajo.estado = estado
    db.commit()
    return legajo


@pytest.mark.parametrize("estado", ["BORRADOR", "PENDIENTE", "EN_REVISION", "OBSERVADO", "COMPLETADO"])
def test_recuperar_acceso_envia_enlace_nuevo_al_email_registrado(
    client, db, catalogo, emails_enviados, estado
):
    legajo = _legajo_en_estado(client, db, estado)
    token_anterior = legajo.token_aspirante

    # Normalizado como en la inscripción (mayúsculas y espacios).
    r = client.post(RECUPERAR, json={"email": " ANA@Example.com ", "numeroDocumento": " 30456789 "})
    assert r.status_code == 202
    assert token_anterior not in r.text

    assert len(emails_enviados) == 1
    assert emails_enviados[0]["para"] == "ana@example.com"
    enlace = re.search(r"legajo=([\w-]+)&token=([\w-]+)", emails_enviados[0]["cuerpo"])
    assert enlace.group(1) == legajo.id
    token = enlace.group(2)
    assert token != token_anterior
    assert token not in r.text

    url = f"/api/v1/legajos/{legajo.id}/seguimiento"
    assert client.get(url, headers={"X-Legajo-Token": token}).status_code == 200
    # El enlace anterior deja de funcionar.
    assert client.get(url, headers={"X-Legajo-Token": token_anterior}).status_code == 403
    # El registro del email no guarda el token.
    registro = db.query(Notificacion).filter(Notificacion.tipo == "LINK_ACCESO").one()
    assert token not in registro.cuerpo


@pytest.mark.parametrize(
    "pedido",
    [
        {"email": "ana@example.com", "numeroDocumento": "31111111"},
        {"email": "otra@example.com", "numeroDocumento": "30456789"},
        {"email": "nadie@example.com", "numeroDocumento": "29999999"},
    ],
)
def test_recuperar_acceso_con_datos_incorrectos_misma_respuesta_sin_email(
    client, db, catalogo, emails_enviados, pedido
):
    legajo = _legajo_en_estado(client, db, "OBSERVADO")
    valido = client.post(RECUPERAR, json={"email": "ana@example.com", "numeroDocumento": "30456789"})
    db.refresh(legajo)
    token = legajo.token_aspirante
    emails_enviados.clear()
    db.query(Notificacion).delete()  # sin la espera entre envíos
    db.commit()

    r = client.post(RECUPERAR, json=pedido)
    assert (r.status_code, r.json()) == (valido.status_code, valido.json())
    assert emails_enviados == []
    db.refresh(legajo)
    assert legajo.token_aspirante == token


@pytest.mark.parametrize("estado", ["RECHAZADO", "VENCIDO", "BAJA", "GRADUADO"])
def test_recuperar_acceso_de_legajo_en_estado_final_no_envia(client, db, catalogo, emails_enviados, estado):
    legajo = _legajo_en_estado(client, db, estado)
    token = legajo.token_aspirante
    r = client.post(RECUPERAR, json={"email": "ana@example.com", "numeroDocumento": "30456789"})
    assert r.status_code == 202
    assert emails_enviados == []
    db.refresh(legajo)
    assert legajo.token_aspirante == token


def test_recuperar_acceso_no_repite_el_email_enseguida(client, db, catalogo, emails_enviados):
    _legajo_en_estado(client, db, "PENDIENTE")
    for _ in range(3):
        r = client.post(RECUPERAR, json={"email": "ana@example.com", "numeroDocumento": "30456789"})
        assert r.status_code == 202
    assert len(emails_enviados) == 1
