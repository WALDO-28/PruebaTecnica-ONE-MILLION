# 🚀 OMC Leads API

API REST para gestión de leads de **One Million Copy SAS**. Construida con **FastAPI + SQLAlchemy + SQLite** (compatible con PostgreSQL y MySQL).

---

## 🛠 Stack tecnológico

| Tecnología | Por qué se eligió |
|---|---|
| **FastAPI** | Alto rendimiento, tipado nativo con Pydantic, Swagger automático |
| **SQLAlchemy** | ORM robusto compatible con SQLite, PostgreSQL y MySQL |
| **SQLite** | Sin instalación externa — lista para usar de inmediato |
| **Pydantic v2** | Validación automática de entradas con mensajes de error claros |
| **SlowAPI** | Rate limiting simple para FastAPI |
| **pytest + httpx** | Tests rápidos con cliente HTTP en memoria |

---

## 📦 Instalación rápida

```bash
# 1. Clonar el repositorio
git clone <tu-repositorio>
cd omc_leads_api

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate          # Linux/Mac
venv\Scripts\activate             # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Edita .env si necesitas cambiar algo (por defecto funciona sin cambios)

# 5. Ejecutar el servidor
uvicorn app.main:app --reload
```

La API queda disponible en: **http://localhost:8000**
Documentación Swagger: **http://localhost:8000/docs**

---

## 🌱 Cargar datos de ejemplo (Seed)

```bash
python seed.py
```

Crea 12 leads de ejemplo con distintas fuentes, presupuestos y productos de interés.

---

## 🐳 Docker

```bash
# Construir y levantar
docker-compose up --build

# Solo levantar (si ya está construido)
docker-compose up

# Detener
docker-compose down
```

---

## 🧪 Ejecutar tests

```bash
pytest tests/ -v
```

Incluye 13 tests que cubren: creación, validaciones, autenticación, paginación, filtros, actualización, soft delete, estadísticas, resumen IA y webhook.

---

## 🔐 Autenticación

Todos los endpoints (excepto `/` y `/leads/webhook`) requieren el header:

```
X-API-Key: omc-secret-key-2024
```

Configurar en `.env`:
```
API_KEY=tu-clave-segura
```

---

## 📡 Endpoints

### Leads

| Método | Ruta | Descripción |
|--------|------|-------------|
| `POST` | `/leads/` | Crear nuevo lead |
| `GET` | `/leads/` | Listar leads (paginado + filtros) |
| `GET` | `/leads/stats` | Estadísticas del pipeline |
| `POST` | `/leads/ai/summary` | Resumen ejecutivo con IA |
| `GET` | `/leads/{id}` | Obtener lead por ID |
| `PATCH` | `/leads/{id}` | Actualizar lead (parcial) |
| `DELETE` | `/leads/{id}` | Eliminar lead (soft delete) |
| `POST` | `/leads/webhook` | Webhook compatible con Typeform |

---

## 🧪 Ejemplos de uso

### Crear un lead
```bash
curl -X POST http://localhost:8000/leads/ \
  -H "X-API-Key: omc-secret-key-2024" \
  -H "Content-Type: application/json" \
  -d '{
    "nombre": "María García",
    "email": "maria@ejemplo.com",
    "telefono": "+57 300 123 4567",
    "fuente": "instagram",
    "producto_interes": "Curso de Marketing Digital",
    "presupuesto": 350.0
  }'
```

### Listar leads con filtros
```bash
# Página 1, 5 por página, solo de Instagram
curl "http://localhost:8000/leads/?page=1&limit=5&fuente=instagram" \
  -H "X-API-Key: omc-secret-key-2024"

# Filtrar por rango de fechas
curl "http://localhost:8000/leads/?fecha_inicio=2024-01-01&fecha_fin=2024-12-31" \
  -H "X-API-Key: omc-secret-key-2024"
```

### Estadísticas
```bash
curl http://localhost:8000/leads/stats \
  -H "X-API-Key: omc-secret-key-2024"
```

### Resumen IA (modo mock sin API key)
```bash
curl -X POST http://localhost:8000/leads/ai/summary \
  -H "X-API-Key: omc-secret-key-2024" \
  -H "Content-Type: application/json" \
  -d '{}'

# Con filtros
curl -X POST http://localhost:8000/leads/ai/summary \
  -H "X-API-Key: omc-secret-key-2024" \
  -H "Content-Type: application/json" \
  -d '{"fuente": "instagram"}'
```

### Webhook Typeform
```bash
curl -X POST http://localhost:8000/leads/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "event_id": "evt_001",
    "event_type": "form_response",
    "form_response": {
      "answers": [
        {"field": {"ref": "nombre"}, "type": "text", "text": "Carlos López"},
        {"field": {"ref": "email"}, "type": "email", "email": "carlos@typeform.com"},
        {"field": {"ref": "fuente"}, "type": "text", "text": "instagram"},
        {"field": {"ref": "presupuesto"}, "type": "number", "number": 600}
      ]
    }
  }'
```

### Actualizar lead
```bash
curl -X PATCH http://localhost:8000/leads/{id} \
  -H "X-API-Key: omc-secret-key-2024" \
  -H "Content-Type: application/json" \
  -d '{"presupuesto": 1000.0}'
```

### Eliminar lead
```bash
curl -X DELETE http://localhost:8000/leads/{id} \
  -H "X-API-Key: omc-secret-key-2024"
```

---

## 🤖 Integración con IA Real

Para usar Claude (Anthropic) en lugar del mock:

1. Descomenta `anthropic==0.40.0` en `requirements.txt`
2. Ejecuta `pip install anthropic`
3. En `.env`:
```
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```

Para OpenAI GPT-4:
```
AI_PROVIDER=openai
OPENAI_API_KEY=sk-...
```

---

## 📁 Estructura del proyecto

```
omc_leads_api/
├── app/
│   ├── main.py              # Punto de entrada, registro de routers
│   ├── core/
│   │   ├── database.py      # Configuración SQLAlchemy
│   │   └── security.py      # API Key + Rate Limiting
│   ├── models/
│   │   └── lead.py          # Modelo ORM (tabla leads)
│   ├── schemas/
│   │   └── lead.py          # Schemas Pydantic (validación)
│   ├── services/
│   │   ├── lead_service.py  # Lógica de negocio CRUD
│   │   └── ai_service.py    # Integración con LLM
│   └── routers/
│       ├── leads.py         # Endpoints /leads
│       └── webhook.py       # Endpoint /leads/webhook
├── tests/
│   └── test_leads.py        # 13 tests automatizados
├── seed.py                  # Script de datos de ejemplo
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## ⚡ Rate Limiting

- Endpoints de lectura: **60 req/min** por IP
- Endpoints de escritura: **30 req/min** por IP  
- Endpoint IA: **10 req/min** por IP (costoso)
- Al superar el límite: HTTP 429 Too Many Requests

Configurar en `.env`:
```
RATE_LIMIT=60/minute
```
