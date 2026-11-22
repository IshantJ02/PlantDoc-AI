"""PlantDoc AI — Timeline Repository"""

from sqlalchemy.orm import Session, joinedload
from sqlalchemy import desc

from app.models.plant_profile import PlantProfile, HealthObservation


class TimelineRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_profile_by_id(self, profile_id: str) -> PlantProfile | None:
        return (
            self.db.query(PlantProfile)
            .options(joinedload(PlantProfile.observations), joinedload(PlantProfile.crop))
            .filter(PlantProfile.id == profile_id)
            .first()
        )

    def list_profiles_by_user(self, user_id: str) -> list[PlantProfile]:
        return (
            self.db.query(PlantProfile)
            .options(joinedload(PlantProfile.crop))
            .filter(PlantProfile.user_id == user_id)
            .order_by(desc(PlantProfile.updated_at))
            .all()
        )

    def create_profile(self, profile: PlantProfile) -> PlantProfile:
        self.db.add(profile)
        self.db.commit()
        self.db.refresh(profile)
        return profile

    def add_observation(self, observation: HealthObservation) -> HealthObservation:
        self.db.add(observation)
        self.db.commit()
        self.db.refresh(observation)
        return observation

    def get_observations(self, profile_id: str) -> list[HealthObservation]:
        return (
            self.db.query(HealthObservation)
            .filter(HealthObservation.plant_profile_id == profile_id)
            .order_by(HealthObservation.observed_at)
            .all()
        )
