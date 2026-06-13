"""Turns 'player A vs player B' into the 26 model diffs the LogReg expects.

Loads the per-player absolute feature vectors (players.json) and pairwise
head-to-head (h2h.json) produced by scripts/build_players_json.py, then rebuilds
MatchInput using the exact diff sign conventions from the training pipeline
(TennisPredictor EDA.ipynb `create_normalized_dataset`).
"""
import json
import os
from typing import List

from app.db.models.schemas import MatchInput, PlayerCard

# Wimbledon constants (the model also takes match context as features)
BEST_OF = 5
DRAW_SIZE = 128

PHOTO_URL_PREFIX = "/static/players"

ELO_GRAD_WINDOWS = (5, 10, 20, 35, 50, 100, 250)


class PlayersService:
    _instance = None
    _players = None      # id -> player dict
    _order = None        # ids in display order (by rank)
    _h2h = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load()
        return cls._instance

    def _load(self):
        data_dir = os.path.join(os.path.dirname(__file__), "data")
        with open(os.path.join(data_dir, "players.json"), encoding="utf-8") as f:
            players = json.load(f)
        with open(os.path.join(data_dir, "h2h.json"), encoding="utf-8") as f:
            self._h2h = json.load(f)
        self._players = {p["id"]: p for p in players}
        self._order = [p["id"] for p in players]

    # ---- public API ----
    def list_players(self) -> List[PlayerCard]:
        return [self._card(self._players[pid]) for pid in self._order]

    def get_card(self, player_id: int) -> PlayerCard:
        return self._card(self._require(player_id))

    def build_match_input(self, p1_id: int, p2_id: int) -> MatchInput:
        p1 = self._require(p1_id)
        p2 = self._require(p2_id)
        h2h, h2h_grass = self._h2h_wins(p1_id, p2_id)

        diffs = {
            "atp_point_diff": p1["atp_points"] - p2["atp_points"],
            # NOTE: rank diff is inverted (lower rank number = stronger player)
            "atp_rank_diff": p2["atp_rank"] - p1["atp_rank"],
            "age_diff": p1["age"] - p2["age"],
            "height_diff": p1["height"] - p2["height"],
            "best_of": BEST_OF,
            "draw_size": DRAW_SIZE,
            "h2h_diff": h2h,
            "h2h_surface_diff": h2h_grass,
            "diff_n_games": p1["n_games"] - p2["n_games"],
            "elo_diff": p1["elo"] - p2["elo"],
            "elo_surface_diff": p1["elo_grass"] - p2["elo_grass"],
        }
        for w in ELO_GRAD_WINDOWS:
            diffs[f"elo_grad_{w}_diff"] = p1[f"elo_grad_{w}"] - p2[f"elo_grad_{w}"]
        for field in ("p_1stin", "p_1stwon", "p_2ndwon", "p_ace",
                      "p_bpsaved", "p_df", "p_svgms", "p_win"):
            diffs[f"{field}_last_2000_diff"] = p1[field] - p2[field]

        return MatchInput(**diffs)

    # ---- helpers ----
    def _require(self, player_id: int) -> dict:
        player = self._players.get(player_id)
        if player is None:
            raise ValueError(f"unknown player id: {player_id}")
        return player

    def _h2h_wins(self, p1_id: int, p2_id: int):
        """Returns (h2h_diff, h2h_grass_diff) = p1 wins - p2 wins."""
        lo, hi = (p1_id, p2_id) if p1_id < p2_id else (p2_id, p1_id)
        cell = self._h2h.get(f"{lo}:{hi}")
        if not cell:
            return 0, 0
        if p1_id == lo:
            return (cell["wins_low"] - cell["wins_high"],
                    cell["grass_low"] - cell["grass_high"])
        return (cell["wins_high"] - cell["wins_low"],
                cell["grass_high"] - cell["grass_low"])

    @staticmethod
    def _card(p: dict) -> PlayerCard:
        return PlayerCard(
            id=p["id"], name=p["name"], country=p["country"], slug=p["slug"],
            photo=f"{PHOTO_URL_PREFIX}/{p['photo']}", atp_rank=p["atp_rank"],
        )


def get_players_service() -> PlayersService:
    return PlayersService()
