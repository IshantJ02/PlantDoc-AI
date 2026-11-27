"""PlantDoc AI — Database Engine and Session Management

Provides SQLAlchemy engine, session factory, and base model class.
Includes automated fallback to local SQLite if PostgreSQL is unreachable.
"""

from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings
from app.core.logging import logger

_BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_SQLITE_FILE = (_BACKEND_DIR / "plantdoc.db").resolve().as_posix()


def _create_database_engine():
    db_url = settings.database_url

    # Normalize legacy postgres:// URI scheme provided by some cloud hosts (Render, Supabase, Neon)
    if db_url.startswith("postgres://"):
        db_url = db_url.replace("postgres://", "postgresql://", 1)

    # Automatically append sslmode=require for remote PostgreSQL connections (Render, Neon, Supabase, etc.)
    if db_url.startswith("postgresql://") and "@" in db_url:
        host_part = db_url.split("@")[-1].split("/")[0]
        if "localhost" not in host_part and "127.0.0.1" not in host_part:
            if "sslmode=" not in db_url:
                separator = "&" if "?" in db_url else "?"
                db_url = f"{db_url}{separator}sslmode=require"

    if db_url.startswith("sqlite"):
        # If relative sqlite URL like sqlite:///./plantdoc.db, anchor to backend directory
        if "plantdoc.db" in db_url and not Path(db_url.replace("sqlite:///", "")).is_absolute():
            db_url = f"sqlite:///{_DEFAULT_SQLITE_FILE}"
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            echo=settings.debug,
        )

    try:
        # Test PostgreSQL connection with a resilient timeout for remote cloud hosts
        eng = create_engine(
            db_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=settings.debug,
            connect_args={"connect_timeout": 15},
        )
        with eng.connect():
            pass
        return eng
    except Exception as e:
        logger.warning(
            f"PostgreSQL connection failed ({e}). Falling back to local SQLite database (sqlite:///{_DEFAULT_SQLITE_FILE})."
        )
        return create_engine(
            f"sqlite:///{_DEFAULT_SQLITE_FILE}",
            connect_args={"check_same_thread": False},
            echo=settings.debug,
        )


engine = _create_database_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""
    pass


def get_db():
    """Dependency that yields a database session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
