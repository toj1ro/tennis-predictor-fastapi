from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.db_models import User
from app.db.models.schemas import StatsResponse
from app.modules.statistics.service import StatisticsService
from app.modules.auth.handlers import get_admin_user

router = APIRouter(tags=["Statistics"])


def get_stats_service(db: Session = Depends(get_db)) -> StatisticsService:
    return StatisticsService(db)


@router.get("/stats", response_model=StatsResponse)
async def get_stats(
    admin: User = Depends(get_admin_user),
    service: StatisticsService = Depends(get_stats_service)
):
    stats = service.get_stats()
    return StatsResponse(**stats)
