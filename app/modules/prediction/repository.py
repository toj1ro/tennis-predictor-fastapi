from sqlalchemy.orm import Session
from app.db.models.db_models import RequestHistory


class PredictionRepository:
    def __init__(self, db: Session):
        self.db = db

    def save_request(self, history_record: RequestHistory) -> RequestHistory:
        self.db.add(history_record)
        self.db.commit()
        self.db.refresh(history_record)
        return history_record
