"""PlantDoc AI — Initialize Database

Creates all tables and seeds initial data.
Run: python init_db.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import engine, Base, SessionLocal

# Import ALL models so they register with Base.metadata
import app.models  # noqa: F401

from app.knowledge.seed_data import seed_database


def main():
    print("PlantDoc AI — Database Initialization")
    print("=" * 45)

    # Create all tables
    print("\n1. Creating database tables...")
    try:
        Base.metadata.create_all(bind=engine)
        print("   Tables created successfully.")
    except Exception as e:
        print(f"   ERROR creating tables: {e}")
        print("\n   Make sure PostgreSQL is running and the database exists.")
        print("   Create it with: CREATE DATABASE plantdoc_ai;")
        sys.exit(1)

    # Seed data
    print("\n2. Seeding knowledge base...")
    db = SessionLocal()
    try:
        seed_database(db)
    except Exception as e:
        print(f"   ERROR seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()

    print("\n" + "=" * 45)
    print("Database initialization complete!")
    print("\nDefault accounts:")
    print("  Admin: admin@plantdoc.ai / admin123")
    print("  Demo:  demo@plantdoc.ai  / demo1234")


if __name__ == "__main__":
    main()
