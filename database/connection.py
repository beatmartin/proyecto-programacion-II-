from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///estacionamiento.db"

engine = create_engine(DATABASE_URL, echo=False)

# Activa la validación de claves foráneas en SQLite en cada conexión
@event.listens_for(Engine, "connect")
def _habilitar_llaves_foraneas(dbapi_connection, connection_record):
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON;")
    cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass

def inicializar_bd() -> None:
    """Crea todas las tablas definidas en los modelos si aún no existen."""
    # Se importan los modelos aquí para registrarlos en Base.metadata antes de crear las tablas
    from database import models
    Base.metadata.create_all(bind=engine)