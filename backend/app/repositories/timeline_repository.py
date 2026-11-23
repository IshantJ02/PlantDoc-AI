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

    def get_observation_by_id(self, observation_id: str) -> HealthObservation | None:
        return (
            self.db.query(HealthObservation)
            .options(
                joinedload(HealthObservation.plant_profile),
                joinedload(HealthObservation.diagnosis),
            )
            .filter(HealthObservation.id == observation_id)
            .first()
        )

    def count_observations_by_user(self, user_id: str) -> int:
        return (
            self.db.query(HealthObservation)
            .join(PlantProfile, HealthObservation.plant_profile_id == PlantProfile.id)
            .filter(PlantProfile.user_id == user_id)
            .count()
        )

    def delete_profile(self, profile_id: str, user_id: str) -> bool:
        profile = (
            self.db.query(PlantProfile)
            .filter(PlantProfile.id == profile_id, PlantProfile.user_id == user_id)
            .first()
        )
        if not profile:
            return False
        self.db.delete(profile)
        self.db.commit()
        return True

    def delete_observation(self, observation_id: str, user_id: str) -> bool:
        obs = self.get_observation_by_id(observation_id)
        if not obs or not obs.plant_profile or obs.plant_profile.user_id != user_id:
            return False
        self.db.delete(obs)
        self.db.commit()
        return True
