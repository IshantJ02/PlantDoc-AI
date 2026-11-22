"""PlantDoc AI — Database Engine and Session Management

Provides SQLAlchemy engine, session factory, and base model class.
Includes automated fallback to local SQLite if PostgreSQL is unreachable.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings
from app.core.logging import logger


def _create_database_engine():
    db_url = settings.database_url
    if db_url.startswith("sqlite"):
        return create_engine(
            db_url,
            connect_args={"check_same_thread": False},
            echo=settings.debug,
        )

    try:
        # Test PostgreSQL connection
        eng = create_engine(
            db_url,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10,
            echo=settings.debug,
            connect_args={"connect_timeout": 3},
        )
        with eng.connect():
            pass
        return eng
    except Exception as e:
        logger.warning(
            f"PostgreSQL connection failed ({e}). Falling back to local SQLite database (sqlite:///./plantdoc.db)."
        )
        return create_engine(
            "sqlite:///./plantdoc.db",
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
