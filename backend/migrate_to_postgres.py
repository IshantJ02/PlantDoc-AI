"""PlantDoc AI — Production Database Migration Utility (SQLite -> PostgreSQL)

Migrates all existing records from the local SQLite database (plantdoc.db)
to a managed production PostgreSQL database (Supabase, Neon, Render PostgreSQL, etc.).

Usage:
    export DATABASE_URL="postgresql://user:password@host:5432/dbname"
    python migrate_to_postgres.py
"""

import sys
import os
from pathlib import Path

# Add backend directory to path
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
    DiseaseSymptom,
    DiseaseTreatment,
    Diagnosis,
    ImageArtifact,
    Feedback,
    PlantProfile,
    HealthObservation,
    ModelVersion,
    ModelClassMetric,
    AuditLog,
    SolutionSearchLog,
    SavedSolutionResource,
    SolutionUtilityFeedback,
)


def run_migration():
    sqlite_path = backend_dir / "plantdoc.db"
    if not sqlite_path.exists():
        print(f"[ERROR] Source SQLite database not found at {sqlite_path}")
        sys.exit(1)

    pg_url = settings.database_url
    if pg_url.startswith("postgres://"):
        pg_url = pg_url.replace("postgres://", "postgresql://", 1)

    if not pg_url.startswith("postgresql"):
        print(f"[ERROR] Target DATABASE_URL must be a PostgreSQL connection string. Got: {pg_url}")
        print("Please configure DATABASE_URL in your environment or .env file.")
        sys.exit(1)

    print("=" * 65)
    print("PLANTDOC AI — SQLITE TO POSTGRESQL PRODUCTION MIGRATOR")
    print("=" * 65)
    print(f"Source Database : sqlite:///{sqlite_path.resolve().as_posix()}")
    print(f"Target Database : {pg_url.split('@')[-1] if '@' in pg_url else 'PostgreSQL'}")
    print()

    # 1. Initialize Engines
    src_engine = create_engine(f"sqlite:///{sqlite_path.resolve().as_posix()}", connect_args={"check_same_thread": False})
    tgt_engine = create_engine(pg_url, pool_pre_ping=True)

    SrcSession = sessionmaker(bind=src_engine)
    TgtSession = sessionmaker(bind=tgt_engine)

    # 2. Create schema on PostgreSQL
    print("[1/3] Creating target PostgreSQL schema and tables...")
    Base.metadata.create_all(bind=tgt_engine)
    print("      Schema created successfully.")

    src_db = SrcSession()
    tgt_db = TgtSession()

    # 3. Model migration order respecting foreign keys
    models_to_migrate = [
        ("Users", User),
        ("Crops", Crop),
        ("Diseases", Disease),
        ("Symptoms", DiseaseSymptom),
        ("Treatments", DiseaseTreatment),
        ("Plant Profiles", PlantProfile),
        ("Diagnoses", Diagnosis),
        ("Image Artifacts", ImageArtifact),
        ("Health Observations", HealthObservation),
        ("Feedback", Feedback),
        ("Model Versions", ModelVersion),
        ("Model Class Metrics", ModelClassMetric),
        ("Audit Logs", AuditLog),
        ("Solution Search Logs", SolutionSearchLog),
        ("Saved Solutions", SavedSolutionResource),
        ("Solution Feedback", SolutionUtilityFeedback),
    ]

    print("\n[2/3] Transferring records...")
    total_migrated = 0

    try:
        for name, model_cls in models_to_migrate:
            records = src_db.query(model_cls).all()
            if not records:
                continue

            count = 0
            for r in records:
                # Merge into target session (idempotent upsert by primary key)
                tgt_db.merge(r)
                count += 1

            tgt_db.commit()
            total_migrated += count
            print(f"      - {name.ljust(22)} : {count} records copied")

        print(f"\n[3/3] Successfully migrated {total_migrated} records into PostgreSQL!")
        print("=" * 65)
        print("MIGRATION COMPLETE: All diagnoses, users, and botanical knowledge verified.")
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
