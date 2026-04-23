"""
Router de Leads — define todos los endpoints de la API.

Cada función corresponde a un endpoint HTTP.
FastAPI genera automáticamente la documentación Swagger a partir
de los tipos, descripciones y ejemplos definidos aquí.

Endpoints:
  POST   /leads              → Crear lead
  GET    /leads              → Listar leads (con filtros y paginación)
  GET    /leads/stats        → Estadísticas
  POST   /leads/ai/summary   → Resumen IA
  GET    /leads/{id}         → Obtener lead por ID
  PATCH  /leads/{id}         → Actualizar lead
  DELETE /leads/{id}         → Eliminar lead (soft delete)
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_api_key, limiter
from app.schemas.lead import (
    LeadCreate, LeadUpdate, LeadResponse, LeadListResponse,
    LeadStats, AIRequest, FuenteEnum
)
from app.services import lead_service, ai_service

# Prefijo y tags se definen en main.py al registrar este router
router = APIRouter()


# ---------------------------------------------------------------------------
# POST /leads — Crear un nuevo lead
# ---------------------------------------------------------------------------
@router.post(
    "/",
    response_model=LeadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar nuevo lead",
    description="Crea un nuevo lead. El email debe ser único y la fuente debe ser un valor permitido.",
)
@limiter.limit("30/minute")   # Límite específico para creación (más restrictivo)
def create_lead(
    request: Request,           # Requerido por SlowAPI para obtener la IP
    data: LeadCreate,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),  # Bloquea si no hay API key válida
):
    """Registra un nuevo lead en el sistema."""
    return lead_service.create_lead(db, data)


# ---------------------------------------------------------------------------
# GET /leads/stats — Estadísticas (ANTES de /{id} para evitar conflicto de rutas)
# ---------------------------------------------------------------------------
@router.get(
    "/stats",
    response_model=LeadStats,
    summary="Estadísticas de leads",
    description="Retorna métricas agregadas: total, distribución por fuente, presupuesto promedio y leads recientes.",
)
@limiter.limit("60/minute")
def get_stats(
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """Calcula y retorna estadísticas del pipeline de leads."""
    return lead_service.get_stats(db)


# ---------------------------------------------------------------------------
# POST /leads/ai/summary — Resumen IA
# ---------------------------------------------------------------------------
@router.post(
    "/ai/summary",
    summary="Resumen ejecutivo con IA",
    description=(
        "Obtiene los leads filtrados y genera un resumen ejecutivo con un LLM. "
        "Soporta Anthropic Claude, OpenAI GPT-4 y modo mock (sin API key)."
    ),
)
@limiter.limit("10/minute")   # Llamadas a IA son costosas, limitar más
async def ai_summary(
    request: Request,
    filters: AIRequest,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """
    Genera un resumen ejecutivo de los leads usando inteligencia artificial.
    Si no hay API key configurada, usa el modo mock que calcula métricas localmente.
    """
    # 1. Obtener leads según los filtros enviados
    leads = lead_service.get_leads_for_ai(
        db,
        fuente=filters.fuente.value if filters.fuente else None,
        fecha_inicio=filters.fecha_inicio,
        fecha_fin=filters.fecha_fin,
    )

    # 2. Enviar al servicio de IA y obtener el resumen
    summary = await ai_service.generate_summary(leads)

    # 3. Retornar el resumen con metadatos del análisis
    return {
        "leads_analizados": len(leads),
        "filtros_aplicados": {
            "fuente": filters.fuente.value if filters.fuente else None,
            "fecha_inicio": filters.fecha_inicio,
            "fecha_fin": filters.fecha_fin,
        },
        "proveedor_ia": ai_service.AI_PROVIDER,
        "resumen": summary,
        "generado_en": datetime.utcnow().isoformat(),
    }


# ---------------------------------------------------------------------------
# GET /leads — Listar leads con paginación y filtros
# ---------------------------------------------------------------------------
@router.get(
    "/",
    response_model=LeadListResponse,
    summary="Listar leads",
    description="Retorna leads paginados con filtros opcionales por fuente y rango de fechas.",
)
@limiter.limit("60/minute")
def list_leads(
    request: Request,
    page: int = Query(default=1, ge=1, description="Número de página"),
    limit: int = Query(default=10, ge=1, le=100, description="Leads por página (máx. 100)"),
    fuente: Optional[FuenteEnum] = Query(default=None, description="Filtrar por canal de captación"),
    fecha_inicio: Optional[datetime] = Query(default=None, description="Fecha inicio (ISO 8601)"),
    fecha_fin: Optional[datetime] = Query(default=None, description="Fecha fin (ISO 8601)"),
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """Lista todos los leads activos con soporte de paginación y filtros."""
    return lead_service.list_leads(
        db,
        page=page,
        limit=limit,
        fuente=fuente.value if fuente else None,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
    )


# ---------------------------------------------------------------------------
# GET /leads/{id} — Obtener lead por ID
# ---------------------------------------------------------------------------
@router.get(
    "/{lead_id}",
    response_model=LeadResponse,
    summary="Obtener lead por ID",
)
@limiter.limit("60/minute")
def get_lead(
    request: Request,
    lead_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """Retorna los datos completos de un lead específico."""
    return lead_service.get_lead_by_id(db, lead_id)


# ---------------------------------------------------------------------------
# PATCH /leads/{id} — Actualizar lead
# ---------------------------------------------------------------------------
@router.patch(
    "/{lead_id}",
    response_model=LeadResponse,
    summary="Actualizar lead",
    description="Actualiza solo los campos enviados. Los campos omitidos no se modifican.",
)
@limiter.limit("30/minute")
def update_lead(
    request: Request,
    lead_id: str,
    data: LeadUpdate,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """Actualización parcial (PATCH) de los campos de un lead."""
    return lead_service.update_lead(db, lead_id, data)


# ---------------------------------------------------------------------------
# DELETE /leads/{id} — Eliminar lead (soft delete)
# ---------------------------------------------------------------------------
@router.delete(
    "/{lead_id}",
    status_code=status.HTTP_200_OK,
    summary="Eliminar lead",
    description="Soft delete — marca el lead como eliminado sin borrarlo de la BD.",
)
@limiter.limit("20/minute")
def delete_lead(
    request: Request,
    lead_id: str,
    db: Session = Depends(get_db),
    _: str = Depends(require_api_key),
):
    """Elimina lógicamente un lead (soft delete)."""
    return lead_service.delete_lead(db, lead_id)
