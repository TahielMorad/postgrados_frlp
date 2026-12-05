"""RF-CORE-004 (búsqueda/listado), BR-009 (inscripción) y NFR de seguridad."""
from io import BytesIO

from openpyxl import load_workbook

from models.legajo import Legajo
from tests.conftest import auth


def poblar(db, catalogo):
    datos = [
        ("30456789", "Pérez", "car-esp", True, "PENDIENTE"),
        ("31111111", "Gómez", "car-mae", False, "ACTIVO"),
        ("32222222", "López", "car-esp", False, "PENDIENTE"),
    ]
    for dni, apellido, carrera, beca, estado in datos:
        db.add(
            Legajo(
                cohorte_id=catalogo["cohorte"].id, carrera_id=carrera, dni=dni, apellido=apellido,
                nombre="X", email=f"{dni}@example.com", solicita_beca=beca, estado=estado,
            )
        )
    db.commit()


def test_busqueda_por_dni(client, db, catalogo, coordinador):
    poblar(db, catalogo)
    r = client.get("/api/v1/legajos", params={"busqueda": "30456789"}, headers=auth(coordinador))
    assert r.status_code == 200
    body = r.json()
    assert body["total"] == 1 and body["items"][0]["apellido"] == "Pérez"


def test_filtros_combinados(client, db, catalogo, coordinador):
    poblar(db, catalogo)
    r = client.get(
        "/api/v1/legajos",
        params={"estado": "PENDIENTE", "cohorte": "coh-2026", "carrera": "car-esp", "beca": "NO"},
        headers=auth(coordinador),
    )
    assert [l["apellido"] for l in r.json()["items"]] == ["López"]


def test_paginacion(client, db, catalogo, coordinador):
    poblar(db, catalogo)
    r = client.get("/api/v1/legajos", params={"tamanio": 2, "pagina": 2}, headers=auth(coordinador))
    body = r.json()
    assert body["total"] == 3 and len(body["items"]) == 1


def test_listado_requiere_coordinador(client, db, catalogo, docente):
    assert client.get("/api/v1/legajos").status_code == 401
    assert client.get("/api/v1/legajos", headers=auth(docente)).status_code == 403


def test_exportacion_excel_columnas_y_formato(client, db, catalogo, coordinador):
    poblar(db, catalogo)
    r = client.get("/api/v1/reportes/legajos.xlsx", params={"estado": "PENDIENTE"}, headers=auth(coordinador))
    assert r.status_code == 200
    libro = load_workbook(BytesIO(r.content))
    hoja = libro["Legajos"]
    encabezados = [c.value for c in hoja[1]]
    assert encabezados == ["Nº Legajo", "Apellido y nombre", "DNI", "Estado", "Carrera", "Fecha inscripción"]
    assert hoja.max_row == 3
    assert hoja["A1"].font.bold
    assert hoja.auto_filter.ref == "A1:F3"
    meta = {fila[0].value: fila[1].value for fila in libro["Metadatos"].iter_rows(min_row=2)}
    assert meta["Filtro: estado"] == "Pendiente"
    assert "Fecha de generación" in meta


def test_detalle_incluye_transiciones(client, db, catalogo, coordinador):
    poblar(db, catalogo)
    legajo = db.query(Legajo).filter(Legajo.dni == "30456789").one()
    r = client.get(f"/api/v1/legajos/{legajo.id}", headers=auth(coordinador))
    assert r.status_code == 200
    assert [t["accion"] for t in r.json()["transiciones"]] == ["REVISAR"]


def test_abrir_inscripcion_cierra_las_demas(client, db, catalogo, coordinador):
    r = client.post(
        "/api/v1/cohortes", json={"anio": 2027, "nombre": "Cohorte 2027"}, headers=auth(coordinador)
    )
    assert r.status_code == 201
    nueva = r.json()["id"]
    r = client.patch(f"/api/v1/cohortes/{nueva}/inscripcion", json={"abierta": True}, headers=auth(coordinador))
    assert r.json()["inscripcion_abierta"] is True
    db.refresh(catalogo["cohorte"])
    assert catalogo["cohorte"].inscripcion_abierta is False


def test_solo_coordinador_abre_inscripcion(client, catalogo, docente):
    r = client.patch("/api/v1/cohortes/coh-2026/inscripcion", json={"abierta": False}, headers=auth(docente))
    assert r.status_code == 403


def test_headers_de_seguridad(client):
    r = client.get("/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src" in r.headers["Content-Security-Policy"]


def test_openapi_en_api_docs(client):
    assert client.get("/api/docs").status_code == 200
    assert client.get("/api/openapi.json").status_code == 200


def test_rate_limit_formulario_publico(client, catalogo):
    from rate_limit import limiter

    limiter.enabled = True
    limiter.reset()
    try:
        codigos = [
            client.get("/api/v1/inscripciones/borrador", params={"email": "x@example.com"}).status_code
            for _ in range(11)
        ]
    finally:
        limiter.enabled = False
    assert codigos[:10] == [404] * 10
    assert codigos[10] == 429


def test_login_y_me(client, coordinador):
    from tests.conftest import PASSWORD

    r = client.post("/api/v1/auth/login", json={"email": coordinador.email, "password": PASSWORD})
    assert r.status_code == 200
    token = r.json()["accessToken"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.json()["rol"] == "COORDINADOR"
    assert client.post("/api/v1/auth/login", json={"email": coordinador.email, "password": "mal"}).status_code == 401
    assert client.get("/api/v1/auth/me", headers={"Authorization": "Bearer basura"}).status_code == 401


def test_exportacion_excel_escapa_formulas(client, db, catalogo, coordinador):
    maliciosos = ['=HYPERLINK("http://x","y")', "+1+1", "-2+3", "@SUM(A1)"]
    for i, apellido in enumerate(maliciosos):
        db.add(
            Legajo(
                cohorte_id=catalogo["cohorte"].id, carrera_id="car-esp", dni=f"3000000{i}",
                apellido=apellido, nombre="Ana", email=f"m{i}@example.com", estado="PENDIENTE",
            )
        )
    db.commit()
    poblar(db, catalogo)
    r = client.get("/api/v1/reportes/legajos.xlsx", headers=auth(coordinador))
    assert r.status_code == 200
    libro = load_workbook(BytesIO(r.content))
    for hoja in libro.worksheets:
        assert all(c.data_type != "f" for fila in hoja.iter_rows() for c in fila)
    nombres = [fila[1].value for fila in libro["Legajos"].iter_rows(min_row=2)]
    for malicioso in maliciosos:
        assert any(n.startswith("'" + malicioso) for n in nombres)
    assert any(n.startswith("Pérez") for n in nombres)


def test_cohorte_sin_numero_recibe_el_siguiente_del_anio(client, db, catalogo, coordinador):
    h = auth(coordinador)
    r = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Cohorte 2026 B"}, headers=h)
    assert r.status_code == 201, r.text
    assert r.json()["numero"] == 2
    r = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Cohorte 2026 C"}, headers=h)
    assert r.json()["numero"] == 3
    r = client.post("/api/v1/cohortes", json={"anio": 2030, "nombre": "Cohorte 2030"}, headers=h)
    assert r.json()["numero"] == 1


def test_cohorte_con_numero_repetido_da_409(client, db, catalogo, coordinador):
    h = auth(coordinador)
    r = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Otra", "numero": 1}, headers=h)
    assert r.status_code == 409
    r = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Otra", "numero": 5}, headers=h)
    assert r.status_code == 201 and r.json()["numero"] == 5
    r = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Sin numero"}, headers=h)
    assert r.json()["numero"] == 6


def test_legajos_aprobados_en_dos_cohortes_del_mismo_anio_tienen_prefijos_distintos(
    client, db, catalogo, coordinador
):
    from tests.core.test_workflow import nuevo_legajo, patch_estado

    h = auth(coordinador)
    segunda = client.post("/api/v1/cohortes", json={"anio": 2026, "nombre": "Cohorte 2026 B"}, headers=h).json()
    a = nuevo_legajo(db, catalogo, dni="30000001")
    b = nuevo_legajo(db, catalogo, dni="30000002")
    b.cohorte_id = segunda["id"]
    db.commit()
    assert patch_estado(client, coordinador, a, "COMPLETADO").json()["numeroLegajo"] == "26-001-001"
    assert patch_estado(client, coordinador, b, "COMPLETADO").json()["numeroLegajo"] == "26-002-001"
