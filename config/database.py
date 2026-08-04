"""Database engine and session lifecycle utilities."""

from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from config.config import get_settings
from models import Base


def _ensure_sqlite_directory(database_url: str) -> None:
    """Create the parent directory when a local SQLite URL is configured."""
    if database_url.startswith("sqlite:///") and not database_url.endswith(":memory:"):
        database_path = Path(database_url.removeprefix("sqlite:///"))
        database_path.parent.mkdir(parents=True, exist_ok=True)


def create_database_engine() -> Engine:
    """Build the SQLAlchemy engine from central settings."""
    database_url = get_settings().database_url
    _ensure_sqlite_directory(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    return create_engine(database_url, connect_args=connect_args)


engine = create_database_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False)


@contextmanager
def get_db() -> Generator[Session, None, None]:
    """Provide a transactional session for the service layer."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def init_db() -> None:
    """Create registered tables and apply lightweight local schema upgrades."""
    Base.metadata.create_all(bind=engine)
    _upgrade_evaluado_email_column()


def _upgrade_evaluado_email_column() -> None:
    """Add the unique email column for existing local SQLite databases."""
    inspector = inspect(engine)
    if "evaluados" not in inspector.get_table_names():
        return
    column_names = {column["name"] for column in inspector.get_columns("evaluados")}
    with engine.begin() as connection:
        if "correo" not in column_names:
            connection.execute(text("ALTER TABLE evaluados ADD COLUMN correo VARCHAR(254)"))
        index_names = {index["name"] for index in inspect(engine).get_indexes("evaluados")}
        if "ix_evaluados_correo" not in index_names:
            connection.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_evaluados_correo ON evaluados (correo)"))
