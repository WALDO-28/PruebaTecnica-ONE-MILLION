"""
Seguridad: autenticación por API Key y rate limiting.

AUTENTICACIÓN
─────────────
Todas las rutas protegidas requieren el header:
    X-API-Key: <tu_api_key>

Si la clave no coincide con API_KEY en .env, la API devuelve 401.

RATE LIMITING
─────────────
Implementado con SlowAPI (wrapper de Limits para FastAPI).
Límite configurado en RATE_LIMIT (ej. "60/minute").
Si se supera el límite, la API devuelve 429 Too Many Requests.
"""

import os
from fastapi import Security, HTTPException, status, Request
from fastapi.security.api_key import APIKeyHeader
from slowapi import Limiter
from slowapi.util import get_remote_address
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Autenticación por API Key
# ---------------------------------------------------------------------------

# Nombre del header HTTP donde el cliente debe enviar la clave
API_KEY_HEADER_NAME = "X-API-Key"
api_key_header = APIKeyHeader(name=API_KEY_HEADER_NAME, auto_error=False)

# Clave esperada — se lee de la variable de entorno API_KEY
VALID_API_KEY = os.getenv("API_KEY", "omc-secret-key-2024")


def require_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Dependency que valida la API Key en cada request protegido.

    FastAPI inyecta automáticamente el valor del header X-API-Key.
    Si está ausente o es incorrecto, lanza HTTP 401.
    """
    if api_key != VALID_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API Key inválida o ausente. Incluye el header X-API-Key.",
        )
    return api_key


# ---------------------------------------------------------------------------
# Rate Limiting con SlowAPI
# ---------------------------------------------------------------------------

# Lee el límite de la variable de entorno; por defecto 60 requests por minuto
RATE_LIMIT = os.getenv("RATE_LIMIT", "60/minute")

# El limiter usa la IP remota del cliente como identificador
limiter = Limiter(key_func=get_remote_address, default_limits=[RATE_LIMIT])
