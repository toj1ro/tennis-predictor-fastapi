from typing import List, Tuple
from sqlalchemy.orm import Session
from app.db.models.db_models import RequestHistory


class StatisticsRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_counts(self) -> Tuple[int, int, int]:
        total = self.db.query(RequestHistory).count()
        success = self.db.query(RequestHistory).filter(RequestHistory.success == True).count()
        failed = self.db.query(RequestHistory).filter(RequestHistory.success == False).count()
        return total, success, failed

    def get_processing_times(self) -> List[float]:
        results = self.db.query(RequestHistory.processing_time_ms).all()
        return [r.processing_time_ms for r in results if r.processing_time_ms is not None]
