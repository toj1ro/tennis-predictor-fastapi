from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class MatchInput(BaseModel):
    """Input features for tennis match prediction (DIFF = Player1 - Player2)"""
    atp_point_diff: float = Field(..., description="ATP points difference")
    atp_rank_diff: float = Field(..., description="ATP rank difference")
    age_diff: float = Field(..., description="Age difference")
    height_diff: float = Field(..., description="Height difference (cm)")
    best_of: int = Field(..., ge=3, le=5, description="Best of 3 or 5 sets")
    draw_size: int = Field(..., description="Tournament draw size")
    h2h_diff: float = Field(..., description="Head-to-head difference")
    h2h_surface_diff: float = Field(..., description="H2H on current surface")
    diff_n_games: float = Field(..., description="Difference in games played")
    elo_diff: float = Field(..., description="ELO rating difference")
    elo_surface_diff: float = Field(..., description="ELO on surface difference")
    elo_grad_5_diff: float = Field(..., description="ELO gradient last 5")
    elo_grad_10_diff: float = Field(..., description="ELO gradient last 10")
    elo_grad_20_diff: float = Field(..., description="ELO gradient last 20")
    elo_grad_35_diff: float = Field(..., description="ELO gradient last 35")
    elo_grad_50_diff: float = Field(..., description="ELO gradient last 50")
    elo_grad_100_diff: float = Field(..., description="ELO gradient last 100")
    elo_grad_250_diff: float = Field(..., description="ELO gradient last 250")
    p_1stin_last_2000_diff: float = Field(..., description="1st serve in diff")
    p_1stwon_last_2000_diff: float = Field(..., description="1st serve won diff")
    p_2ndwon_last_2000_diff: float = Field(..., description="2nd serve won diff")
    p_ace_last_2000_diff: float = Field(..., description="Ace diff")
    p_bpsaved_last_2000_diff: float = Field(..., description="BP saved diff")
    p_df_last_2000_diff: float = Field(..., description="Double faults diff")
    p_svgms_last_2000_diff: float = Field(..., description="Service games diff")
    p_win_last_2000_diff: float = Field(..., description="Win diff")

    def to_feature_array(self):
        return [
            self.atp_point_diff, self.atp_rank_diff, self.age_diff,
            self.height_diff, self.best_of, self.draw_size,
            self.h2h_diff, self.h2h_surface_diff, self.diff_n_games,
            self.elo_diff, self.elo_surface_diff,
            self.elo_grad_5_diff, self.elo_grad_10_diff, self.elo_grad_20_diff,
            self.elo_grad_35_diff, self.elo_grad_50_diff, self.elo_grad_100_diff,
            self.elo_grad_250_diff,
            self.p_1stin_last_2000_diff, self.p_1stwon_last_2000_diff,
            self.p_2ndwon_last_2000_diff, self.p_ace_last_2000_diff,
            self.p_bpsaved_last_2000_diff, self.p_df_last_2000_diff,
            self.p_svgms_last_2000_diff, self.p_win_last_2000_diff
        ]


class PredictionResponse(BaseModel):
    predicted_winner: int
    win_probability: float
    player1_win_prob: float
    player2_win_prob: float


class PlayerCard(BaseModel):
    """Lightweight player info for the UI gallery."""
    id: int
    name: str
    country: str
    slug: str
    photo: str
    atp_rank: int


class MatchByPlayersRequest(BaseModel):
    player1_id: int
    player2_id: int


class MatchPredictionResponse(BaseModel):
    player1: PlayerCard
    player2: PlayerCard
    predicted_winner: int
    win_probability: float
    player1_win_prob: float
    player2_win_prob: float


class HistoryItem(BaseModel):
    id: int
    timestamp: datetime
    request_json: str
    predicted_winner: int
    prediction_probability: float
    processing_time_ms: float
    success: bool
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class HistoryResponse(BaseModel):
    total_count: int
    items: List[HistoryItem]


class StatsResponse(BaseModel):
    total_requests: int
    successful_requests: int
    failed_requests: int
    processing_time_mean: float
    processing_time_p50: float
    processing_time_p95: float
    processing_time_p99: float


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None
    is_admin: bool = False


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)


class UserResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True
