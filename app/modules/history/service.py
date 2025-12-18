from typing import List, Tuple
from sqlalchemy.orm import Session
from app.db.models.db_models import RequestHistory
from app.modules.history.repository import HistoryRepository


class HistoryService:
    def __init__(self, db: Session):
        self.repository = HistoryRepository(db)

    def get_history(self, limit: int = 100, offset: int = 0) -> Tuple[List[RequestHistory], int]:
        return self.repository.get_all(limit, offset)

    def clear_history(self) -> int:
        return self.repository.delete_all()
