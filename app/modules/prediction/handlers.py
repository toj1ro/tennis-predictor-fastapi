import time
from typing import List
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models.schemas import (
    MatchInput, PredictionResponse, PlayerCard,
    MatchByPlayersRequest, MatchPredictionResponse,
)
from app.db.models.db_models import RequestHistory
from app.modules.prediction.service import get_prediction_service, PredictionService
from app.modules.prediction.players_service import get_players_service, PlayersService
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


@router.get("/players", response_model=List[PlayerCard])
async def list_players(players: PlayersService = Depends(get_players_service)):
    return players.list_players()


@router.post("/predict/match", response_model=MatchPredictionResponse)
async def predict_by_players(
    req: MatchByPlayersRequest,
    service: PredictionService = Depends(get_prediction_service),
    players: PlayersService = Depends(get_players_service),
    repository: PredictionRepository = Depends(get_repository),
):
    start_time = time.time()

    try:
        match_input = players.build_match_input(req.player1_id, req.player2_id)
        match_input_swapped = players.build_match_input(req.player2_id, req.player1_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    history_record = RequestHistory(request_json=match_input.model_dump_json())
    try:
        # Symmetric prediction: average both player orderings so the favorite
        # doesn't depend on which slot a player is dropped into.
        predicted_winner, win_prob, p1_prob, p2_prob = service.predict_symmetric(
            match_input.to_feature_array(),
            match_input_swapped.to_feature_array(),
        )
        processing_time = (time.time() - start_time) * 1000

        history_record.predicted_winner = predicted_winner
        history_record.prediction_probability = win_prob
        history_record.processing_time_ms = processing_time
        history_record.response_json = PredictionResponse(
            predicted_winner=predicted_winner,
            win_probability=round(win_prob, 4),
            player1_win_prob=round(p1_prob, 4),
            player2_win_prob=round(p2_prob, 4),
        ).model_dump_json()
        history_record.success = True
        repository.save_request(history_record)

        return MatchPredictionResponse(
            player1=players.get_card(req.player1_id),
            player2=players.get_card(req.player2_id),
            predicted_winner=predicted_winner,
            win_probability=round(win_prob, 4),
            player1_win_prob=round(p1_prob, 4),
            player2_win_prob=round(p2_prob, 4),
        )
    except Exception as e:
        processing_time = (time.time() - start_time) * 1000
        history_record.processing_time_ms = processing_time
        history_record.success = False
        history_record.error_message = str(e)
        repository.save_request(history_record)
        raise HTTPException(status_code=403, detail="модель не смогла обработать данные")
