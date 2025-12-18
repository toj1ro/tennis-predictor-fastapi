from typing import Dict
import numpy as np
from sqlalchemy.orm import Session
from app.modules.statistics.repository import StatisticsRepository


class StatisticsService:
    def __init__(self, db: Session):
        self.repository = StatisticsRepository(db)

    def get_stats(self) -> Dict:
        total, success, failed = self.repository.get_counts()

        if total == 0:
            return {
                "total_requests": 0,
                "successful_requests": 0,
                "failed_requests": 0,
                "processing_time_mean": 0.0,
                "processing_time_p50": 0.0,
                "processing_time_p95": 0.0,
                "processing_time_p99": 0.0
            }

        times = self.repository.get_processing_times()

        if times:
            mean = float(np.mean(times))
            p50 = float(np.percentile(times, 50))
            p95 = float(np.percentile(times, 95))
            p99 = float(np.percentile(times, 99))
        else:
            mean = p50 = p95 = p99 = 0.0

        return {
            "total_requests": total,
            "successful_requests": success,
            "failed_requests": failed,
            "processing_time_mean": round(mean, 2),
            "processing_time_p50": round(p50, 2),
            "processing_time_p95": round(p95, 2),
            "processing_time_p99": round(p99, 2)
        }
