"""PlantDoc AI — Disease Repository"""

from sqlalchemy.orm import Session, joinedload

from app.models.disease import Disease
from app.models.crop import Crop


class DiseaseRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, disease_id: str) -> Disease | None:
        return (
            self.db.query(Disease)
            .options(joinedload(Disease.crop))
            .filter(Disease.id == disease_id)
            .first()
        )

    def get_by_crop_id(self, crop_id: str) -> list[Disease]:
        return (
            self.db.query(Disease)
            .filter(Disease.crop_id == crop_id, Disease.is_active.is_(True))
            .order_by(Disease.name)
            .all()
        )

    def get_by_class_label(self, class_label: str) -> Disease | None:
        return (
            self.db.query(Disease)
            .options(joinedload(Disease.crop))
            .filter(Disease.class_label == class_label)
            .first()
        )

    def get_by_crop_and_name(self, crop_id: str, name: str) -> Disease | None:
        return (
            self.db.query(Disease)
            .filter(Disease.crop_id == crop_id, Disease.name.ilike(name))
            .first()
        )

    def list_all(self) -> list[Disease]:
        return (
            self.db.query(Disease)
            .options(joinedload(Disease.crop))
            .order_by(Disease.name)
            .all()
        )

    def list_active(self) -> list[Disease]:
        return (
            self.db.query(Disease)
            .options(joinedload(Disease.crop))
            .filter(Disease.is_active.is_(True))
            .order_by(Disease.name)
            .all()
        )

    def search(self, query: str, limit: int = 20) -> list[Disease]:
        """Search diseases by name, symptoms, or crop name."""
        search_term = f"%{query}%"
        return (
            self.db.query(Disease)
            .options(joinedload(Disease.crop))
            .join(Crop)
            .filter(
                Disease.is_active.is_(True),
                (
                    Disease.name.ilike(search_term)
                    | Disease.symptoms.ilike(search_term)
                    | Disease.causes.ilike(search_term)
                    | Crop.name.ilike(search_term)
                ),
            )
            .limit(limit)
            .all()
        )

    def create(self, disease: Disease) -> Disease:
        self.db.add(disease)
        self.db.commit()
        self.db.refresh(disease)
        return disease

    def update(self, disease: Disease) -> Disease:
        self.db.commit()
        self.db.refresh(disease)
        return disease

    def count(self) -> int:
        return self.db.query(Disease).filter(Disease.is_active.is_(True)).count()
