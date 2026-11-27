"""PlantDoc AI — Production Database Migration Utility (SQLite -> PostgreSQL)

Migrates all existing records from the local SQLite database (plantdoc.db)
to a managed production PostgreSQL database (Supabase, Neon, Render PostgreSQL, etc.).

Usage:
    python migrate_to_postgres.py [POSTGRES_URL]
    
    Or set DATABASE_URL environment variable:
    $env:DATABASE_URL="postgresql://user:pass@host/db"
    python migrate_to_postgres.py
"""

import sys
import os
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.database import Base
from app.models import (
    User,
    Crop,
    Disease,
    PlantProfile,
    Diagnosis,
    ImageArtifact,
    HealthObservation,
    Feedback,
    ModelVersion,
    ModelClassMetric,
    AuditLog,
    SolutionResource,
    SolutionSearchLog,
)


def normalize_postgres_url(url: str) -> str:
    """Normalize Postgres URL and enforce SSL for remote cloud databases."""
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql://", 1)

    if url.startswith("postgresql://") and "@" in url:
        host_part = url.split("@")[-1].split("/")[0]
        if "localhost" not in host_part and "127.0.0.1" not in host_part:
            if "sslmode=" not in url:
                separator = "&" if "?" in url else "?"
                url = f"{url}{separator}sslmode=require"
    return url


def run_migration():
    sqlite_path = backend_dir / "plantdoc.db"
    if not sqlite_path.exists():
        print(f"[ERROR] Source SQLite database not found at {sqlite_path}")
        sys.exit(1)

    # Allow passing target URL via command line argument or environment variable
    pg_url = None
    if len(sys.argv) > 1 and sys.argv[1].strip():
        pg_url = sys.argv[1].strip()
    else:
        pg_url = os.getenv("DATABASE_URL") or settings.database_url

    pg_url = normalize_postgres_url(pg_url)

    if not pg_url.startswith("postgresql"):
        print(f"[ERROR] Target database URL must be a PostgreSQL connection string. Got: {pg_url}")
        print("Please provide a valid PostgreSQL URL as an argument or via the DATABASE_URL environment variable.")
        sys.exit(1)

    masked_target = pg_url.split("@")[-1] if "@" in pg_url else "PostgreSQL"
    print("=" * 65)
    print("PLANTDOC AI — SQLITE TO POSTGRESQL PRODUCTION MIGRATOR")
    print("=" * 65)
    print(f"Source Database : sqlite:///{sqlite_path.resolve().as_posix()}")
    print(f"Target Database : {masked_target}")
    print("=" * 65)

    # 1. Initialize Engines
    print("\n[1/4] Connecting to databases...")
    src_engine = create_engine(
        f"sqlite:///{sqlite_path.resolve().as_posix()}",
        connect_args={"check_same_thread": False},
    )
    tgt_engine = create_engine(
        pg_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 15},
    )

    # Test target connection
    try:
        with tgt_engine.connect() as test_conn:
            res = test_conn.execute(text("SELECT version();")).scalar()
            print(f"      Connected successfully to: {res.split(',')[0]}")
    except Exception as e:
        print(f"\n[ERROR] Failed to connect to PostgreSQL: {e}")
        print("Please check your database credentials, host, and network connectivity.")
        sys.exit(1)

    # 2. Create schema on PostgreSQL
    print("\n[2/4] Ensuring target PostgreSQL schema and tables exist...")
    Base.metadata.create_all(bind=tgt_engine)
    print("      Target schema verified and synchronized.")

    SrcSession = sessionmaker(bind=src_engine)
    TgtSession = sessionmaker(bind=tgt_engine)

    src_db = SrcSession()
    tgt_db = TgtSession()

    # 3. Model migration order respecting foreign key constraints
    models_to_migrate = [
        ("Users", User),
        ("Crops", Crop),
        ("Diseases", Disease),
        ("Plant Profiles", PlantProfile),
        ("Model Versions", ModelVersion),
        ("Model Class Metrics", ModelClassMetric),
        ("Diagnoses", Diagnosis),
        ("Image Artifacts", ImageArtifact),
        ("Health Observations", HealthObservation),
        ("Feedback", Feedback),
        ("Audit Logs", AuditLog),
        ("Solution Resources", SolutionResource),
        ("Solution Search Logs", SolutionSearchLog),
    ]

    print("\n[3/4] Transferring records...")
    total_migrated = 0

    try:
        for name, model_cls in models_to_migrate:
            # Query all rows using the model
            records = src_db.query(model_cls).all()
            if not records:
                print(f"      - {name.ljust(22)} : 0 records (skipped)")
                continue

            count = 0
            for r in records:
                tgt_db.merge(r)
                count += 1
                if count % 200 == 0:
                    tgt_db.flush()

            tgt_db.commit()
            total_migrated += count
            print(f"      - {name.ljust(22)} : {count} records copied")

        # 4. Synchronize PostgreSQL sequences (e.g., diagnoses diagnosis_number)
        print("\n[4/4] Synchronizing PostgreSQL autoincrement sequences...")
        with tgt_engine.connect() as conn:
            try:
                seq_sql = text("""
                    SELECT setval(
                        pg_get_serial_sequence('diagnoses', 'diagnosis_number'),
                        coalesce(max(diagnosis_number), 1)
                    ) FROM diagnoses;
                """)
                conn.execute(seq_sql)
                conn.commit()
                print("      Diagnoses sequence successfully synchronized.")
            except Exception as seq_err:
                print(f"      Note: Sequence adjustment skipped ({seq_err})")

        print("\n" + "=" * 65)
        print(f"MIGRATION COMPLETE: {total_migrated} total records migrated into PostgreSQL.")
        print("All users, crops, diseases, diagnoses, and artifacts are now live in PostgreSQL!")
        print("=" * 65)

    except Exception as e:
        tgt_db.rollback()
        print(f"\n[ERROR] Migration failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        src_db.close()
        tgt_db.close()


if __name__ == "__main__":
    run_migration()
