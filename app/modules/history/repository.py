from typing import List, Tuple
from sqlalchemy.orm import Session
from app.db.models.db_models import RequestHistory


class HistoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self, limit: int = 100, offset: int = 0) -> Tuple[List[RequestHistory], int]:
        total = self.db.query(RequestHistory).count()
        records = (
            self.db.query(RequestHistory)
            .order_by(RequestHistory.timestamp.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )
        return records, total

    def delete_all(self) -> int:
        count = self.db.query(RequestHistory).delete()
        self.db.commit()
        return count
