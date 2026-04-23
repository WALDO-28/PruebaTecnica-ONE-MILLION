"""
Modelo ORM del Lead — mapea la clase Python a la tabla `leads` en la BD.

SQLAlchemy traduce cada atributo de la clase a una columna SQL.
Al llamar `Base.metadata.create_all(engine)` en main.py, esta tabla
se crea automáticamente si no existe.
"""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, Float, Boolean, DateTime, Text
from sqlalchemy.sql import func

from app.core.database import Base


class Lead(Base):
    """
    Tabla `leads` — almacena cada persona interesada capturada
    desde los distintos canales de marketing.
    """

    __tablename__ = "leads"

    # ── Identificador ────────────────────────────────────────────────────────
    # UUID como string para compatibilidad con SQLite y PostgreSQL sin extensiones
    id = Column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),  # Genera UUID automáticamente
        index=True,
    )

    # ── Datos del lead ───────────────────────────────────────────────────────
    nombre = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False, unique=True, index=True)
    telefono = Column(String(50), nullable=True)

    # Fuente de captación — valores permitidos validados en el schema (Pydantic)
    fuente = Column(String(50), nullable=False, index=True)

    producto_interes = Column(String(300), nullable=True)

    # Presupuesto en USD — opcional
    presupuesto = Column(Float, nullable=True)

    # ── Soft delete ──────────────────────────────────────────────────────────
    # En lugar de borrar físicamente el registro, lo marcamos como eliminado.
    # Esto preserva el historial y permite recuperar datos si se necesita.
    deleted = Column(Boolean, default=False, nullable=False)

    # ── Timestamps automáticos ───────────────────────────────────────────────
    # server_default=func.now() → la BD asigna el valor al insertar
    # onupdate=func.now()       → la BD actualiza el valor en cada UPDATE
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)

    def __repr__(self) -> str:
        return f"<Lead id={self.id} nombre={self.nombre} email={self.email}>"
