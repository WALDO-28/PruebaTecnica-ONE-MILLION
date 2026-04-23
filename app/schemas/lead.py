"""
Schemas Pydantic — definen la forma y validación de los datos de entrada/salida.

Pydantic valida automáticamente los tipos y restricciones al momento de
deserializar el JSON del request, antes de que el código del endpoint se ejecute.

Separamos los schemas en:
  - LeadCreate  → campos para crear un lead (POST)
  - LeadUpdate  → campos para actualizar (PATCH) — todos opcionales
  - LeadResponse → forma en que la API devuelve un lead al cliente
  - LeadStats    → respuesta del endpoint de estadísticas
  - AIRequest    → filtros para el endpoint de resumen IA
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum

from pydantic import BaseModel, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Enum de fuentes permitidas
# Centralizar los valores aquí evita strings "mágicos" en toda la aplicación
# ---------------------------------------------------------------------------
class FuenteEnum(str, Enum):
    instagram    = "instagram"
    facebook     = "facebook"
    landing_page = "landing_page"
    referido     = "referido"
    otro         = "otro"


# ---------------------------------------------------------------------------
# Schema de creación
# ---------------------------------------------------------------------------
class LeadCreate(BaseModel):
    """Datos requeridos para registrar un nuevo lead (POST /leads)."""

    nombre: str = Field(
        ...,
        min_length=2,
        max_length=200,
        description="Nombre completo del lead (mínimo 2 caracteres)",
        examples=["María García"],
    )
    email: EmailStr = Field(
        ...,
        description="Email válido y único del lead",
        examples=["maria@ejemplo.com"],
    )
    telefono: Optional[str] = Field(
        None,
        max_length=50,
        description="Número de teléfono (opcional)",
        examples=["+57 300 123 4567"],
    )
    fuente: FuenteEnum = Field(
        ...,
        description="Canal de captación del lead",
        examples=["instagram"],
    )
    producto_interes: Optional[str] = Field(
        None,
        max_length=300,
        description="Producto o servicio de interés",
        examples=["Curso de Marketing Digital"],
    )
    presupuesto: Optional[float] = Field(
        None,
        ge=0,                             # Mayor o igual a 0 (no presupuestos negativos)
        description="Presupuesto disponible en USD",
        examples=[500.0],
    )

    @field_validator("nombre")
    @classmethod
    def nombre_no_solo_espacios(cls, v: str) -> str:
        """Rechaza nombres que solo contienen espacios en blanco."""
        if v.strip() == "":
            raise ValueError("El nombre no puede estar vacío o contener solo espacios")
        return v.strip()


# ---------------------------------------------------------------------------
# Schema de actualización (PATCH)
# Todos los campos son Optional — solo se actualizan los que se envíen
# ---------------------------------------------------------------------------
class LeadUpdate(BaseModel):
    """Campos actualizables de un lead (PATCH /leads/:id)."""

    nombre: Optional[str] = Field(None, min_length=2, max_length=200)
    telefono: Optional[str] = Field(None, max_length=50)
    fuente: Optional[FuenteEnum] = None
    producto_interes: Optional[str] = Field(None, max_length=300)
    presupuesto: Optional[float] = Field(None, ge=0)


# ---------------------------------------------------------------------------
# Schema de respuesta (lo que devuelve la API al cliente)
# ---------------------------------------------------------------------------
class LeadResponse(BaseModel):
    """Representación completa de un lead en las respuestas de la API."""

    id: str
    nombre: str
    email: str
    telefono: Optional[str]
    fuente: str
    producto_interes: Optional[str]
    presupuesto: Optional[float]
    deleted: bool
    created_at: datetime
    updated_at: datetime

    # from_attributes=True permite crear este schema desde un objeto ORM (SQLAlchemy)
    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Respuesta paginada para GET /leads
# ---------------------------------------------------------------------------
class LeadListResponse(BaseModel):
    """Respuesta de listado con metadatos de paginación."""

    data: List[LeadResponse]
    total: int          # Total de leads que coinciden con el filtro
    page: int
    limit: int
    pages: int          # Total de páginas = ceil(total / limit)


# ---------------------------------------------------------------------------
# Estadísticas
# ---------------------------------------------------------------------------
class FuenteCount(BaseModel):
    """Conteo de leads por canal de captación."""
    fuente: str
    total: int


class LeadStats(BaseModel):
    """Respuesta de GET /leads/stats."""
    total_leads: int
    leads_por_fuente: List[FuenteCount]
    promedio_presupuesto: Optional[float]       # None si ningún lead tiene presupuesto
    leads_ultimos_7_dias: int


# ---------------------------------------------------------------------------
# Filtros para el endpoint de IA
# ---------------------------------------------------------------------------
class AIRequest(BaseModel):
    """
    Parámetros opcionales para filtrar los leads antes de enviarlos al LLM.
    Si no se envía ningún filtro, el resumen incluye todos los leads activos.
    """
    fuente: Optional[FuenteEnum] = Field(None, description="Filtrar por canal")
    fecha_inicio: Optional[datetime] = Field(None, description="Fecha de inicio del rango")
    fecha_fin: Optional[datetime] = Field(None, description="Fecha de fin del rango")


# ---------------------------------------------------------------------------
# Schema para Webhook (simula Typeform)
# ---------------------------------------------------------------------------
class WebhookPayload(BaseModel):
    """
    Payload que simula la estructura de un webhook de Typeform.
    Typeform envía las respuestas del formulario en `form_response.answers`.
    """
    event_id: str = Field(..., description="ID único del evento")
    event_type: str = Field(default="form_response")
    form_response: dict = Field(..., description="Respuestas del formulario")
