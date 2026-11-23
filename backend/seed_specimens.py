"""PlantDoc AI — Seed Sample Plant Profiles and Observations

Populates representative botanical specimens and longitudinal observation timelines
for admin@plantdoc.ai and demo@plantdoc.ai, linking real image artifacts and diagnoses.
"""

import sys
import os
from datetime import datetime, timezone, timedelta

sys.path.insert(0, os.path.dirname(__file__))

from app.core.database import SessionLocal
from app.models.user import User
from app.models.crop import Crop
from app.models.diagnosis import Diagnosis
from app.models.plant_profile import PlantProfile, HealthObservation


def seed_plant_profiles():
    db = SessionLocal()
    try:
        existing = db.query(PlantProfile).count()
        if existing > 0:
            print(f"Plant profiles already exist ({existing}). Skipping seed.")
            return

        admin = db.query(User).filter(User.email == "admin@plantdoc.ai").first()
        demo = db.query(User).filter(User.email == "demo@plantdoc.ai").first()
        tomato_crop = db.query(Crop).filter(Crop.name == "Tomato").first()
        apple_crop = db.query(Crop).filter(Crop.name == "Apple").first()

        now = datetime.now(timezone.utc)

        # Find existing Tomato diagnoses for admin
        tomato_diags = (
            db.query(Diagnosis)
            .filter(Diagnosis.user_id == admin.id, Diagnosis.crop_name == "Tomato")
            .limit(3)
            .all()
        )

        apple_diags = (
            db.query(Diagnosis)
            .filter(Diagnosis.user_id == admin.id, Diagnosis.crop_name == "Apple")
            .limit(2)
            .all()
        )

        users_to_seed = []
        if admin:
            users_to_seed.append((admin, True))
        if demo:
            users_to_seed.append((demo, False))

        for user, is_admin in users_to_seed:
            # Profile 1: Tomato
            p1 = PlantProfile(
                user_id=user.id,
                crop_id=tomato_crop.id if tomato_crop else None,
                name="Solanum lycopersicum — Specimen #104",
                location="Research Greenhouse B, Bench 12",
                notes="Heirloom tomato monitored longitudinally for foliar symptom progression under 80% relative humidity.",
                created_at=now - timedelta(days=15),
            )
            db.add(p1)
            db.flush()

            # Observations for Profile 1
            diag_h = tomato_diags[0] if tomato_diags else None
            diag_m = tomato_diags[1] if len(tomato_diags) > 1 else None
            diag_s = tomato_diags[2] if len(tomato_diags) > 2 else None

            obs1 = HealthObservation(
                plant_profile_id=p1.id,
                diagnosis_id=diag_h.id if diag_h else None,
                observed_at=now - timedelta(days=14),
                severity_category="healthy_very_mild",
                severity_score=0.05,
                affected_area_percentage=1.7,
                disease_name="Healthy Foliage",
                notes="Baseline inspection. Leaf lamina uniform green, no necrotic lesions detected.",
            )
            obs2 = HealthObservation(
                plant_profile_id=p1.id,
                diagnosis_id=diag_m.id if diag_m else None,
                observed_at=now - timedelta(days=7),
                severity_category="mild",
                severity_score=0.28,
                affected_area_percentage=11.7,
                disease_name="Septoria Leaf Spot",
                notes="Emergence of discrete circular brown lesions (1-2mm) on lower tier foliage. Chlorotic halos developing.",
            )
            obs3 = HealthObservation(
                plant_profile_id=p1.id,
                diagnosis_id=diag_s.id if diag_s else None,
                observed_at=now - timedelta(days=1),
                severity_category="moderate",
                severity_score=0.55,
                affected_area_percentage=18.4,
                disease_name="Septoria Leaf Spot",
                notes="Lesion enlargement and coalescence. Fungal pycnidia visible under hand lens; leaf margins curling.",
            )
            db.add_all([obs1, obs2, obs3])

            # Profile 2: Apple
            p2 = PlantProfile(
                user_id=user.id,
                crop_id=apple_crop.id if apple_crop else None,
                name="Malus domestica — Honeycrisp Block Alpha",
                location="Orchard Row 4, North Exposure",
                notes="Semi-dwarf apple tree monitored post-bloom for foliar scab and rust resistance.",
                created_at=now - timedelta(days=12),
            )
            db.add(p2)
            db.flush()

            diag_a1 = apple_diags[0] if apple_diags else None
            diag_a2 = apple_diags[1] if len(apple_diags) > 1 else None

            obs_a1 = HealthObservation(
                plant_profile_id=p2.id,
                diagnosis_id=diag_a1.id if diag_a1 else None,
                observed_at=now - timedelta(days=10),
                severity_category="healthy_very_mild",
                severity_score=0.04,
                affected_area_percentage=1.2,
                disease_name="Healthy",
                notes="Spur leaves fully expanded, healthy chlorophyll distribution.",
            )
            obs_a2 = HealthObservation(
                plant_profile_id=p2.id,
                diagnosis_id=diag_a2.id if diag_a2 else None,
                observed_at=now - timedelta(days=2),
                severity_category="mild",
                severity_score=0.32,
                affected_area_percentage=8.5,
                disease_name="Apple Scab",
                notes="Olive-green velvety subcircular lesions detected along primary midrib.",
            )
            db.add_all([obs_a1, obs_a2])

        db.commit()
        print("Successfully seeded specimen plant profiles and longitudinal health observations.")
    except Exception as e:
        db.rollback()
        print(f"Error seeding profiles: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_plant_profiles()
