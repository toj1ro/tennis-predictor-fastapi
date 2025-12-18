import time
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.schemas import MatchInput, PredictionResponse
from app.db.models.db_models import RequestHistory
from app.modules.prediction.service import get_prediction_service, PredictionService
from app.modules.prediction.repository import PredictionRepository

router = APIRouter(tags=["Prediction"])


def get_repository(db: Session = Depends(get_db)) -> PredictionRepository:
    return PredictionRepository(db)


@router.post("/forward", response_model=PredictionResponse)
async def predict_match(
    match_input: MatchInput,
    service: PredictionService = Depends(get_prediction_service),
    repository: PredictionRepository = Depends(get_repository)
):
    start_time = time.time()

    history_record = RequestHistory(request_json=match_input.model_dump_json())

    try:
        features = match_input.to_feature_array()
        predicted_winner, win_prob, p1_prob, p2_prob = service.predict(features)

        processing_time = (time.time() - start_time) * 1000

        response = PredictionResponse(
            predicted_winner=predicted_winner,
            win_probability=round(win_prob, 4),
            player1_win_prob=round(p1_prob, 4),
            player2_win_prob=round(p2_prob, 4)
        )

        history_record.predicted_winner = predicted_winner
        history_record.prediction_probability = win_prob
        history_record.processing_time_ms = processing_time
        history_record.response_json = response.model_dump_json()
        history_record.success = True
        repository.save_request(history_record)

        return response

    except ValueError as e:
        processing_time = (time.time() - start_time) * 1000
        history_record.processing_time_ms = processing_time
        history_record.success = False
        history_record.error_message = str(e)
        repository.save_request(history_record)
        raise HTTPException(status_code=400, detail="bad request")

    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        history_record.processing_time_ms = processing_time
        history_record.success = False
        history_record.error_message = str(e)
        repository.save_request(history_record)
        raise HTTPException(status_code=403, detail="модель не смогла обработать данные")
