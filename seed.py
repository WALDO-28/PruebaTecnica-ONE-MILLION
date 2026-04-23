"""
Script de seed — puebla la base de datos con leads de ejemplo.

Crea 12 leads con datos variados para facilitar las pruebas:
  - Distintas fuentes (todos los canales)
  - Con y sin presupuesto
  - Con y sin teléfono
  - Distintos productos de interés

Uso:
    python seed.py

El script es idempotente: si un email ya existe, lo omite sin errores.
"""

import sys
import os

# Asegurar que el módulo app esté en el path cuando se ejecuta desde la raíz
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.core.database import SessionLocal, engine, Base
from app.models.lead import Lead

# Crear tablas si no existen (útil al ejecutar seed en entorno limpio)
Base.metadata.create_all(bind=engine)

# ---------------------------------------------------------------------------
# Datos de ejemplo
# ---------------------------------------------------------------------------
SAMPLE_LEADS = [
    {
        "nombre": "María García López",
        "email": "maria.garcia@ejemplo.com",
        "telefono": "+57 300 123 4567",
        "fuente": "instagram",
        "producto_interes": "Curso de Marketing Digital",
        "presupuesto": 350.0,
    },
    {
        "nombre": "Carlos Rodríguez",
        "email": "carlos.rodriguez@gmail.com",
        "telefono": "+57 311 234 5678",
        "fuente": "facebook",
        "producto_interes": "Mentoría de Negocios Online",
        "presupuesto": 800.0,
    },
    {
        "nombre": "Ana Martínez",
        "email": "ana.martinez@hotmail.com",
        "telefono": None,
        "fuente": "landing_page",
        "producto_interes": "Curso de Copywriting",
        "presupuesto": 200.0,
    },
    {
        "nombre": "Luis Hernández",
        "email": "luis.hernandez@empresa.co",
        "telefono": "+57 320 345 6789",
        "fuente": "referido",
        "producto_interes": "Consultoría de Ventas",
        "presupuesto": 1500.0,
    },
    {
        "nombre": "Sofía Pérez",
        "email": "sofia.perez@correo.com",
        "telefono": "+57 315 456 7890",
        "fuente": "instagram",
        "producto_interes": "Curso de Redes Sociales",
        "presupuesto": 150.0,
    },
    {
        "nombre": "Diego Torres",
        "email": "diego.torres@outlook.com",
        "telefono": None,
        "fuente": "otro",
        "producto_interes": None,
        "presupuesto": None,
    },
    {
        "nombre": "Valentina Gómez",
        "email": "valentina.gomez@negocios.com",
        "telefono": "+57 301 567 8901",
        "fuente": "facebook",
        "producto_interes": "Masterclass de E-commerce",
        "presupuesto": 600.0,
    },
    {
        "nombre": "Andrés Sánchez",
        "email": "andres.sanchez@mail.co",
        "telefono": "+57 316 678 9012",
        "fuente": "landing_page",
        "producto_interes": "Programa de Afiliados",
        "presupuesto": 100.0,
    },
    {
        "nombre": "Camila Ramírez",
        "email": "camila.ramirez@digital.com",
        "telefono": None,
        "fuente": "referido",
        "producto_interes": "Curso de Productividad",
        "presupuesto": 250.0,
    },
    {
        "nombre": "Sebastián Morales",
        "email": "sebastian.morales@startup.co",
        "telefono": "+57 322 789 0123",
        "fuente": "instagram",
        "producto_interes": "Mentoría de Emprendimiento",
        "presupuesto": 2000.0,
    },
    {
        "nombre": "Isabella Vargas",
        "email": "isabella.vargas@creadores.com",
        "telefono": "+57 313 890 1234",
        "fuente": "facebook",
        "producto_interes": "Curso de Creación de Contenido",
        "presupuesto": 450.0,
    },
    {
        "nombre": "Mateo Jiménez",
        "email": "mateo.jimenez@emprendedor.co",
        "telefono": None,
        "fuente": "landing_page",
        "producto_interes": "Programa de Ingresos Pasivos",
        "presupuesto": 750.0,
    },
]


def run_seed():
    """Inserta los leads de ejemplo, omitiendo los que ya existen."""
    db = SessionLocal()
    created = 0
    skipped = 0

    print("🌱 Iniciando seed de la base de datos...\n")

    for lead_data in SAMPLE_LEADS:
        # Verificar si ya existe el email
        existing = db.query(Lead).filter(Lead.email == lead_data["email"]).first()
        if existing:
            print(f"  ⏭  Omitido (ya existe): {lead_data['email']}")
            skipped += 1
            continue

        lead = Lead(**lead_data)
        db.add(lead)
        db.commit()
        db.refresh(lead)
        print(f"  ✅ Creado: {lead.nombre} ({lead.email}) — {lead.fuente}")
        created += 1

    db.close()
    print(f"\n✔ Seed completado: {created} leads creados, {skipped} omitidos.")


if __name__ == "__main__":
    run_seed()
