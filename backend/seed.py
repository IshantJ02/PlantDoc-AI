"""PlantDoc AI — Database Seed Script

Run: python -m seed
"""

import sys
import os

# Add parent to path
sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.knowledge.seed_data import seed_database


def main():
    print("PlantDoc AI — Database Seeder")
    print("=" * 40)
    db = SessionLocal()
    try:
        seed_database(db)
    except Exception as e:
        print(f"Error during seeding: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()
