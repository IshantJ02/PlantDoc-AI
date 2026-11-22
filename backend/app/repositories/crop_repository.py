"""PlantDoc AI — Crop Repository"""

from sqlalchemy.orm import Session

from app.models.crop import Crop


class CropRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, crop_id: str) -> Crop | None:
        return self.db.query(Crop).filter(Crop.id == crop_id).first()

    def get_by_name(self, name: str) -> Crop | None:
        return self.db.query(Crop).filter(Crop.name.ilike(name)).first()

    def list_active(self) -> list[Crop]:
        return (
            self.db.query(Crop)
            .filter(Crop.is_active.is_(True))
            .order_by(Crop.display_order, Crop.name)
            .all()
        )

    def list_all(self) -> list[Crop]:
        return self.db.query(Crop).order_by(Crop.display_order, Crop.name).all()

    def create(self, crop: Crop) -> Crop:
        self.db.add(crop)
        self.db.commit()
        self.db.refresh(crop)
        return crop

    def update(self, crop: Crop) -> Crop:
        self.db.commit()
        self.db.refresh(crop)
        return crop

    def count(self) -> int:
        return self.db.query(Crop).filter(Crop.is_active.is_(True)).count()
