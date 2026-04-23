"""
Punto de entrada principal de la API OMC Leads.

Configura la aplicación FastAPI con:
- Metadatos para Swagger UI
- Registro de routers (leads, webhook)
- Middleware de CORS (permite peticiones desde cualquier origen)
- Creación automática de tablas en la base de datos al iniciar
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import engine, Base
from app.routers import leads, webhook

# ---------------------------------------------------------------------------
# Crear todas las tablas definidas en los modelos (si no existen)
# Esto reemplaza las migraciones manuales para un entorno de desarrollo ágil.
# ---------------------------------------------------------------------------
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Instancia principal de FastAPI con metadatos para la doc automática (Swagger)
# ---------------------------------------------------------------------------
app = FastAPI(
    title="OMC Leads API",
    description=(
        "API REST para gestión de leads de One Million Copy SAS. "
        "Registra, consulta, actualiza y elimina leads provenientes "
        "de distintos canales de marketing. Incluye integración con IA "
        "para generación de resúmenes ejecutivos."
    ),
    version="1.0.0",
    contact={"name": "Waldo Castro", "email": "waldocastro2895@gmail.com"},
)

# ---------------------------------------------------------------------------
# CORS: permite que clientes web (frontends, Postman, etc.) consuman la API
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],        # En producción: especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Registro de routers — cada archivo en /routers agrupa endpoints relacionados
# ---------------------------------------------------------------------------
app.include_router(leads.router, prefix="/leads", tags=["Leads"])
app.include_router(webhook.router, prefix="/leads", tags=["Webhook"])


@app.get("/", tags=["Health"])
def health_check():
    """Endpoint raíz — verifica que el servidor esté corriendo."""
    return {"status": "ok", "message": "OMC Leads API v1.0.0 activa"}
