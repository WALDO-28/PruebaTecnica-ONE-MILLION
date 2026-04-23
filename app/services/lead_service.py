"""
Capa de servicios (lógica de negocio) para Leads.

Separa la lógica de acceso a datos de los endpoints (routers).
Los routers solo orquestan — esta capa hace el trabajo real.

Beneficios de esta separación:
  - Los tests pueden probar la lógica sin levantar un servidor HTTP
  - Si cambiamos de ORM o BD, solo se modifica esta capa
  - El código de los routers queda limpio y legible
"""

import math
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session
from sqlalchemy import func
from fastapi import HTTPException, status

from app.models.lead import Lead
from app.schemas.lead import LeadCreate, LeadUpdate


# ---------------------------------------------------------------------------
# CRUD básico
# ---------------------------------------------------------------------------

def create_lead(db: Session, data: LeadCreate) -> Lead:
    """
    Crea un nuevo lead en la base de datos.

    Verifica antes que no exista otro lead con el mismo email
    (la restricción unique en la BD también lo garantiza, pero
    damos un mensaje de error más amigable aquí).
    """
    # Verificación de email duplicado con mensaje descriptivo
    existing = db.query(Lead).filter(Lead.email == data.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un lead con el email '{data.email}'.",
        )

    # Convertir el schema Pydantic a un dict y desempacar en el modelo ORM
    lead = Lead(**data.model_dump())
    db.add(lead)
    db.commit()
    db.refresh(lead)  # Recarga el objeto desde la BD para obtener id, timestamps, etc.
    return lead


def get_lead_by_id(db: Session, lead_id: str) -> Lead:
    """
    Obtiene un lead activo por su ID.
    Lanza 404 si no existe o fue eliminado (soft delete).
    """
    lead = db.query(Lead).filter(Lead.id == lead_id, Lead.deleted == False).first()
    if not lead:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Lead con id '{lead_id}' no encontrado.",
        )
    return lead


def list_leads(
    db: Session,
    page: int = 1,
    limit: int = 10,
    fuente: Optional[str] = None,
    fecha_inicio: Optional[datetime] = None,
    fecha_fin: Optional[datetime] = None,
) -> dict:
    """
    Lista leads con paginación y filtros opcionales.

    Retorna un dict con los leads de la página actual y metadatos
    (total, página actual, total de páginas).
    """
    # Consulta base: solo leads no eliminados, ordenados del más reciente al más antiguo
    query = db.query(Lead).filter(Lead.deleted == False).order_by(Lead.created_at.desc())

    # ── Filtros opcionales ────────────────────────────────────────────────────
    if fuente:
        query = query.filter(Lead.fuente == fuente)
    if fecha_inicio:
        query = query.filter(Lead.created_at >= fecha_inicio)
    if fecha_fin:
        # Incluir todo el día de fecha_fin sumando 23:59:59
        end_of_day = fecha_fin.replace(hour=23, minute=59, second=59)
        query = query.filter(Lead.created_at <= end_of_day)

    total = query.count()

    # ── Paginación ────────────────────────────────────────────────────────────
    offset = (page - 1) * limit
    leads = query.offset(offset).limit(limit).all()
    total_pages = math.ceil(total / limit) if total > 0 else 1

    return {
        "data": leads,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": total_pages,
    }


def update_lead(db: Session, lead_id: str, data: LeadUpdate) -> Lead:
    """
    Actualiza solo los campos enviados en el request (PATCH parcial).

    exclude_unset=True es clave: convierte solo los campos que el cliente
    envió explícitamente, ignorando los que no vinieron en el JSON.
    """
    lead = get_lead_by_id(db, lead_id)

    # Solo actualiza los campos presentes en el payload
    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(lead, field, value)

    db.commit()
    db.refresh(lead)
    return lead


def delete_lead(db: Session, lead_id: str) -> dict:
    """
    Realiza un soft delete — marca el lead como eliminado sin borrarlo físicamente.

    Ventajas del soft delete:
      - Permite recuperar datos eliminados por error
      - Mantiene la integridad referencial si hay otras tablas relacionadas
      - El historial de leads permanece para auditorías
    """
    lead = get_lead_by_id(db, lead_id)
    lead.deleted = True
    db.commit()
    return {"message": f"Lead '{lead.nombre}' eliminado correctamente.", "id": lead_id}


# ---------------------------------------------------------------------------
# Estadísticas
# ---------------------------------------------------------------------------

def get_stats(db: Session) -> dict:
    """
    Calcula estadísticas agregadas de los leads activos.

    Usa funciones de agregación de SQL (COUNT, AVG, GROUP BY) en lugar
    de traer todos los registros a Python, lo que es mucho más eficiente.
    """
    base_query = db.query(Lead).filter(Lead.deleted == False)

    # Total de leads activos
    total = base_query.count()

    # Leads agrupados por fuente — devuelve [(fuente, count), ...]
    por_fuente_raw = (
        db.query(Lead.fuente, func.count(Lead.id).label("total"))
        .filter(Lead.deleted == False)
        .group_by(Lead.fuente)
        .all()
    )
    leads_por_fuente = [{"fuente": f, "total": t} for f, t in por_fuente_raw]

    # Promedio de presupuesto (solo leads que tienen presupuesto)
    avg_result = (
        db.query(func.avg(Lead.presupuesto))
        .filter(Lead.deleted == False, Lead.presupuesto.isnot(None))
        .scalar()
    )
    promedio_presupuesto = round(float(avg_result), 2) if avg_result else None

    # Leads creados en los últimos 7 días
    hace_7_dias = datetime.utcnow() - timedelta(days=7)
    ultimos_7 = base_query.filter(Lead.created_at >= hace_7_dias).count()

    return {
        "total_leads": total,
        "leads_por_fuente": leads_por_fuente,
        "promedio_presupuesto": promedio_presupuesto,
        "leads_ultimos_7_dias": ultimos_7,
    }


# ---------------------------------------------------------------------------
# Obtener leads filtrados (reutilizado por el servicio de IA)
# ---------------------------------------------------------------------------

def get_leads_for_ai(
    db: Session,
    fuente: Optional[str] = None,
    fecha_inicio: Optional[datetime] = None,
    fecha_fin: Optional[datetime] = None,
) -> list:
    """
    Recupera los leads según filtros para enviárselos al LLM.
    Retorna la lista completa (sin paginación) para que la IA tenga
    el contexto completo del conjunto filtrado.
    """
    query = db.query(Lead).filter(Lead.deleted == False).order_by(Lead.created_at.desc())

    if fuente:
        query = query.filter(Lead.fuente == fuente)
    if fecha_inicio:
        query = query.filter(Lead.created_at >= fecha_inicio)
    if fecha_fin:
        query = query.filter(Lead.created_at <= fecha_fin)

    return query.all()
