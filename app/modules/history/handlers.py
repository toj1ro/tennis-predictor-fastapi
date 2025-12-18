from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.db_models import User
from app.db.models.schemas import HistoryResponse, HistoryItem
from app.modules.history.service import HistoryService
from app.modules.auth.handlers import get_admin_user

router = APIRouter(tags=["History"])


def get_history_service(db: Session = Depends(get_db)) -> HistoryService:
    return HistoryService(db)


@router.get("/history", response_model=HistoryResponse)
async def get_history(
    limit: int = 100,
    offset: int = 0,
    admin: User = Depends(get_admin_user),
    service: HistoryService = Depends(get_history_service)
):
    records, total = service.get_history(limit, offset)

    items = [
        HistoryItem(
            id=r.id,
            timestamp=r.timestamp,
            request_json=r.request_json or "",
            predicted_winner=r.predicted_winner or 0,
            prediction_probability=r.prediction_probability or 0.0,
            processing_time_ms=r.processing_time_ms or 0.0,
            success=r.success,
            error_message=r.error_message
        )
        for r in records
    ]

    return HistoryResponse(total_count=total, items=items)


@router.delete("/history")
async def delete_history(
    admin: User = Depends(get_admin_user),
    service: HistoryService = Depends(get_history_service)
):
    deleted = service.clear_history()
    return {"message": "History deleted successfully", "deleted_count": deleted}
