"""
Configuración de la base de datos con SQLAlchemy.

Usa SQLite por defecto (archivo local, sin servidor externo necesario).
Para cambiar a PostgreSQL o MySQL, basta con modificar DATABASE_URL en .env:
  - PostgreSQL: postgresql://user:password@localhost/omc_leads
  - MySQL:      mysql+pymysql://user:password@localhost/omc_leads

SQLAlchemy maneja la conexión de forma transparente con cualquiera de estos motores.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Carga variables de entorno desde el archivo .env (si existe)
load_dotenv()

# Lee la URL de la base de datos; cae en SQLite si no está definida
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./omc_leads.db")

# ---------------------------------------------------------------------------
# Crear el motor de conexión
# connect_args solo es necesario para SQLite (evita errores de hilos múltiples)
# ---------------------------------------------------------------------------
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

# ---------------------------------------------------------------------------
# Fábrica de sesiones: cada request HTTP abre y cierra su propia sesión
# autocommit=False → los cambios deben confirmarse explícitamente con commit()
# autoflush=False  → no envía queries a la BD hasta que se lo pedimos
# ---------------------------------------------------------------------------
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Clase base de la que heredan todos los modelos ORM
Base = declarative_base()


def get_db():
    """
    Dependency de FastAPI que inyecta una sesión de BD en cada endpoint.

    Uso en un router:
        @router.get("/ejemplo")
        def mi_endpoint(db: Session = Depends(get_db)):
            ...

    El bloque try/finally garantiza que la sesión se cierre aunque ocurra un error.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
