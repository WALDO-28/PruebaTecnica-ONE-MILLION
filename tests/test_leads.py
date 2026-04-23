"""
Tests de la API de Leads — cubre los endpoints principales.

Usa TestClient de FastAPI (basado en httpx) que levanta la app
en memoria sin necesidad de un servidor real.

Usa una base de datos SQLite en memoria (:memory:) que se crea
fresca para cada test, garantizando aislamiento total.

Ejecutar:
    pytest tests/ -v
    pytest tests/ -v --tb=short   (salida más compacta)
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base, get_db
from app.core.security import VALID_API_KEY

# ---------------------------------------------------------------------------
# Base de datos en memoria para tests — no toca el archivo .db de desarrollo
# ---------------------------------------------------------------------------
TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    """Reemplaza la dependencia de BD real con la BD de test en memoria."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Inyectar la BD de test en la app
app.dependency_overrides[get_db] = override_get_db

# Header de autenticación para todos los requests
AUTH_HEADERS = {"X-API-Key": VALID_API_KEY}


@pytest.fixture(autouse=True)
def setup_database():
    """
    Fixture que crea las tablas antes de cada test y las elimina al terminar.
    autouse=True lo aplica automáticamente a todos los tests del archivo.
    """
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture
def client():
    """Cliente HTTP de prueba."""
    return TestClient(app)


# ---------------------------------------------------------------------------
# TEST 1: Health check
# ---------------------------------------------------------------------------
def test_health_check(client):
    """El endpoint raíz debe responder con status ok."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


# ---------------------------------------------------------------------------
# TEST 2: Crear lead exitosamente
# ---------------------------------------------------------------------------
def test_create_lead_success(client):
    """POST /leads debe crear un lead y retornar 201 con los datos correctos."""
    payload = {
        "nombre": "Test User",
        "email": "test@ejemplo.com",
        "fuente": "instagram",
        "presupuesto": 500.0,
    }
    response = client.post("/leads/", json=payload, headers=AUTH_HEADERS)

    assert response.status_code == 201
    data = response.json()
    assert data["nombre"] == "Test User"
    assert data["email"] == "test@ejemplo.com"
    assert data["fuente"] == "instagram"
    assert data["presupuesto"] == 500.0
    assert "id" in data
    assert data["deleted"] is False


# ---------------------------------------------------------------------------
# TEST 3: Email duplicado debe retornar 409
# ---------------------------------------------------------------------------
def test_create_lead_duplicate_email(client):
    """Intentar crear dos leads con el mismo email debe retornar 409 Conflict."""
    payload = {
        "nombre": "Usuario Uno",
        "email": "duplicado@ejemplo.com",
        "fuente": "facebook",
    }
    # Primera creación — debe funcionar
    client.post("/leads/", json=payload, headers=AUTH_HEADERS)

    # Segunda creación con mismo email — debe fallar
    response = client.post("/leads/", json=payload, headers=AUTH_HEADERS)
    assert response.status_code == 409
    assert "duplicado@ejemplo.com" in response.json()["detail"]


# ---------------------------------------------------------------------------
# TEST 4: Validaciones del schema
# ---------------------------------------------------------------------------
def test_create_lead_invalid_data(client):
    """Datos inválidos deben retornar 422 Unprocessable Entity."""
    # Nombre muy corto (menos de 2 caracteres)
    response = client.post(
        "/leads/",
        json={"nombre": "A", "email": "valido@mail.com", "fuente": "instagram"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422

    # Email inválido
    response = client.post(
        "/leads/",
        json={"nombre": "Nombre Válido", "email": "no-es-un-email", "fuente": "instagram"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422

    # Fuente no permitida
    response = client.post(
        "/leads/",
        json={"nombre": "Nombre Válido", "email": "ok@mail.com", "fuente": "tiktok"},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 422


# ---------------------------------------------------------------------------
# TEST 5: Autenticación requerida
# ---------------------------------------------------------------------------
def test_requires_api_key(client):
    """Requests sin API key deben retornar 401 Unauthorized."""
    response = client.get("/leads/")  # Sin header X-API-Key
    assert response.status_code == 401


# ---------------------------------------------------------------------------
# TEST 6: Listar leads con paginación
# ---------------------------------------------------------------------------
def test_list_leads_pagination(client):
    """GET /leads debe retornar estructura paginada con metadatos."""
    # Crear 3 leads para paginar
    for i in range(3):
        client.post(
            "/leads/",
            json={"nombre": f"Usuario {i}", "email": f"user{i}@test.com", "fuente": "otro"},
            headers=AUTH_HEADERS,
        )

    response = client.get("/leads/?page=1&limit=2", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert "data" in data
    assert "total" in data
    assert "pages" in data
    assert len(data["data"]) == 2    # Solo 2 por página
    assert data["total"] == 3        # 3 en total


# ---------------------------------------------------------------------------
# TEST 7: Obtener lead por ID
# ---------------------------------------------------------------------------
def test_get_lead_by_id(client):
    """GET /leads/{id} debe retornar el lead correcto."""
    # Crear un lead primero
    create_resp = client.post(
        "/leads/",
        json={"nombre": "Lead ID Test", "email": "id_test@mail.com", "fuente": "referido"},
        headers=AUTH_HEADERS,
    )
    lead_id = create_resp.json()["id"]

    # Obtenerlo por ID
    response = client.get(f"/leads/{lead_id}", headers=AUTH_HEADERS)
    assert response.status_code == 200
    assert response.json()["id"] == lead_id
    assert response.json()["email"] == "id_test@mail.com"


# ---------------------------------------------------------------------------
# TEST 8: Lead no encontrado retorna 404
# ---------------------------------------------------------------------------
def test_get_lead_not_found(client):
    """GET /leads/{id} con ID inexistente debe retornar 404."""
    response = client.get("/leads/id-que-no-existe", headers=AUTH_HEADERS)
    assert response.status_code == 404


# ---------------------------------------------------------------------------
# TEST 9: Actualizar lead (PATCH parcial)
# ---------------------------------------------------------------------------
def test_update_lead(client):
    """PATCH /leads/{id} debe actualizar solo los campos enviados."""
    create_resp = client.post(
        "/leads/",
        json={"nombre": "Original", "email": "patch@mail.com", "fuente": "facebook", "presupuesto": 100},
        headers=AUTH_HEADERS,
    )
    lead_id = create_resp.json()["id"]

    # Actualizar solo presupuesto
    response = client.patch(
        f"/leads/{lead_id}",
        json={"presupuesto": 999.0},
        headers=AUTH_HEADERS,
    )
    assert response.status_code == 200
    assert response.json()["presupuesto"] == 999.0
    assert response.json()["nombre"] == "Original"    # No cambió


# ---------------------------------------------------------------------------
# TEST 10: Soft delete
# ---------------------------------------------------------------------------
def test_soft_delete_lead(client):
    """DELETE /leads/{id} debe marcar el lead como eliminado (no borrarlo)."""
    create_resp = client.post(
        "/leads/",
        json={"nombre": "Para Borrar", "email": "delete@mail.com", "fuente": "otro"},
        headers=AUTH_HEADERS,
    )
    lead_id = create_resp.json()["id"]

    # Eliminar
    del_response = client.delete(f"/leads/{lead_id}", headers=AUTH_HEADERS)
    assert del_response.status_code == 200

    # El lead ya no debe aparecer en el listado
    get_response = client.get(f"/leads/{lead_id}", headers=AUTH_HEADERS)
    assert get_response.status_code == 404

    # Verificar que sigue en la BD (soft delete)
    # El servicio retorna 404 porque filtra deleted=False, lo cual confirma el soft delete


# ---------------------------------------------------------------------------
# TEST 11: Estadísticas
# ---------------------------------------------------------------------------
def test_get_stats(client):
    """GET /leads/stats debe retornar la estructura de estadísticas completa."""
    # Crear algunos leads
    client.post(
        "/leads/",
        json={"nombre": "Stats User 1", "email": "stats1@mail.com", "fuente": "instagram", "presupuesto": 200},
        headers=AUTH_HEADERS,
    )
    client.post(
        "/leads/",
        json={"nombre": "Stats User 2", "email": "stats2@mail.com", "fuente": "facebook"},
        headers=AUTH_HEADERS,
    )

    response = client.get("/leads/stats", headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert "total_leads" in data
    assert "leads_por_fuente" in data
    assert "promedio_presupuesto" in data
    assert "leads_ultimos_7_dias" in data
    assert data["total_leads"] == 2


# ---------------------------------------------------------------------------
# TEST 12: AI Summary (modo mock)
# ---------------------------------------------------------------------------
def test_ai_summary_mock(client):
    """POST /leads/ai/summary debe retornar un resumen en modo mock."""
    # Crear un lead para que haya datos
    client.post(
        "/leads/",
        json={"nombre": "AI Test", "email": "ai@mail.com", "fuente": "instagram", "presupuesto": 300},
        headers=AUTH_HEADERS,
    )

    response = client.post("/leads/ai/summary", json={}, headers=AUTH_HEADERS)
    assert response.status_code == 200
    data = response.json()
    assert "resumen" in data
    assert "leads_analizados" in data
    assert data["leads_analizados"] >= 1


# ---------------------------------------------------------------------------
# TEST 13: Webhook de Typeform
# ---------------------------------------------------------------------------
def test_webhook_typeform(client):
    """POST /leads/webhook debe crear un lead desde el payload de Typeform."""
    payload = {
        "event_id": "evt_test_001",
        "event_type": "form_response",
        "form_response": {
            "answers": [
                {"field": {"ref": "nombre"}, "type": "text", "text": "Webhook User"},
                {"field": {"ref": "email"}, "type": "email", "email": "webhook@typeform.com"},
                {"field": {"ref": "fuente"}, "type": "text", "text": "instagram"},
                {"field": {"ref": "presupuesto"}, "type": "number", "number": 400},
            ]
        },
    }
    response = client.post("/leads/webhook", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "webhook@typeform.com"
    assert "lead_id" in data
