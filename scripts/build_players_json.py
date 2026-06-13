"""One-off data-prep: build per-player absolute feature vectors for the
Wimbledon 2026 demo roster.

Reads the ATP match history (JeffSackmann CSVs) from the companion TennisPredictor
repo and reproduces the feature engineering from its EDA.ipynb
(`create_normalized_dataset`) -- pre-match Elo, grass Elo, Elo gradients, career
serve-stat means (the "LAST_2000" rolling means collapse to career means because no
player has >2000 matches in the filtered set), games played, and pairwise head-to-head.

Instead of collapsing everything into per-match diffs (as the training pipeline does),
we emit, for each roster player, their *latest* absolute vector. The backend then
computes the 26 model diffs at request time using the exact same sign conventions.

Output (committed into the backend, consumed at runtime -- the model.pkl philosophy):
    app/modules/prediction/data/players.json
    app/modules/prediction/data/h2h.json

Run:  venv/Scripts/python.exe scripts/build_players_json.py
"""
from __future__ import annotations

import glob
import json
import os
import re
import unicodedata
from collections import defaultdict

import numpy as np
import pandas as pd

# --- paths ---
ATP_GLOB = r"D:\Projects\TennisPredictor\DATASETS\atp_matches_*.csv"
OUT_DIR = os.path.join(
    os.path.dirname(__file__), "..", "app", "modules", "prediction", "data"
)

# --- model / tournament constants ---
ELO_K = 42
ELO_INIT = 1500.0
ELO_GRAD_WINDOWS = (5, 10, 20, 35, 50, 100, 250)
GRASS = "Grass"

# Wimbledon 2026 demo field (ATP men). Names use JeffSackmann spelling; any not
# found in the data (e.g. players who debuted after the 2024 dataset) are reported
# and skipped. Edit freely and re-run.
ROSTER = [
    "Carlos Alcaraz", "Jannik Sinner", "Novak Djokovic", "Alexander Zverev",
    "Daniil Medvedev", "Taylor Fritz", "Casper Ruud", "Holger Rune",
    "Andrey Rublev", "Alex De Minaur", "Grigor Dimitrov", "Stefanos Tsitsipas",
    "Tommy Paul", "Ben Shelton", "Lorenzo Musetti", "Frances Tiafoe",
    "Hubert Hurkacz", "Ugo Humbert", "Sebastian Korda", "Karen Khachanov",
    "Felix Auger Aliassime", "Jack Draper", "Matteo Berrettini", "Cameron Norrie",
    "Jordan Thompson", "Alejandro Tabilo", "Arthur Fils", "Tomas Machac",
    "Flavio Cobolli", "Jakub Mensik", "Denis Shapovalov", "Gael Monfils",
]

# raw stat columns -> output field name (career mean of each per match)
STAT_FIELDS = {
    "1stIn": "p_1stin",
    "1stWon": "p_1stwon",
    "2ndWon": "p_2ndwon",
    "ace": "p_ace",
    "bpSaved": "p_bpsaved",
    "df": "p_df",
    "SvGms": "p_svgms",
}

DROPNA_SUBSET = [
    "winner_id", "loser_id", "winner_ht", "loser_ht", "winner_age", "loser_age",
    "w_ace", "w_df", "w_svpt", "w_1stIn", "w_1stWon", "w_2ndWon", "w_SvGms",
    "w_bpSaved", "w_bpFaced", "l_ace", "l_df", "l_svpt", "l_1stIn", "l_1stWon",
    "l_2ndWon", "l_SvGms", "l_bpSaved", "l_bpFaced", "winner_rank",
    "loser_rank", "winner_rank_points", "loser_rank_points", "surface",
]


def _norm(name: str) -> str:
    """lowercase, strip accents/punctuation for fuzzy name matching."""
    s = unicodedata.normalize("NFKD", str(name))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z ]", " ", s.lower())
    return re.sub(r"\s+", " ", s).strip()


def _slug(name: str) -> str:
    s = unicodedata.normalize("NFKD", str(name))
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9]+", "-", s.lower())
    return s.strip("-")


def load_and_clean() -> pd.DataFrame:
    frames = [pd.read_csv(f) for f in sorted(glob.glob(ATP_GLOB))]
    df = pd.concat(frames, ignore_index=True)
    df = df.dropna(subset=DROPNA_SUBSET).reset_index(drop=True)
    df = df.loc[
        (df["winner_ht"] >= 140)
        & (df["loser_ht"] >= 140)
        & (df["minutes"].isna() | (df["minutes"] <= 664))
        & (df["l_bpSaved"].isna() | (df["l_bpSaved"] >= 0))
    ].reset_index(drop=True)
    df["match_idx"] = np.arange(len(df))
    df["tourney_date"] = pd.to_datetime(df["tourney_date"], format="%Y%m%d")
    return df


def compute_elo(df: pd.DataFrame):
    """Single chronological pass: returns final global Elo, final grass Elo, and
    each player's ordered list of pre-match global Elos (for gradients)."""
    d = df.sort_values(["tourney_date", "match_idx"], kind="stable")
    elo = defaultdict(lambda: ELO_INIT)
    elo_grass = defaultdict(lambda: ELO_INIT)
    pre_series = defaultdict(list)

    for r in d.itertuples(index=False):
        w, l, surf = r.winner_id, r.loser_id, r.surface
        ew, el = elo[w], elo[l]
        pre_series[w].append(ew)
        pre_series[l].append(el)
        exp_w = 1.0 / (1.0 + 10 ** ((el - ew) / 400.0))
        elo[w] = ew + ELO_K * (1 - exp_w)
        elo[l] = el + ELO_K * (0 - (1 - exp_w))
        if surf == GRASS:
            gw, gl = elo_grass[w], elo_grass[l]
            exp_gw = 1.0 / (1.0 + 10 ** ((gl - gw) / 400.0))
            elo_grass[w] = gw + ELO_K * (1 - exp_gw)
            elo_grass[l] = gl + ELO_K * (0 - (1 - exp_gw))
    return elo, elo_grass, pre_series


def elo_gradients(pre_list: list, current_elo: float) -> dict:
    """Match training's PLAYER_ELO_PRE.diff(w) evaluated at the next (hypothetical)
    match: gradient_w = current_elo - pre_elo_w_matches_ago. 0 if not enough history."""
    series = pre_list + [current_elo]  # current = pre-match elo of the next match
    out = {}
    for w in ELO_GRAD_WINDOWS:
        out[f"elo_grad_{w}"] = (
            round(series[-1] - series[-1 - w], 4) if len(series) > w else 0.0
        )
    return out


def build_long(df: pd.DataFrame) -> pd.DataFrame:
    """One row per player per match with static + stat fields (winner & loser views)."""
    def side(prefix: str, is_winner: int) -> pd.DataFrame:
        cols = {
            f"{prefix}_id": "player_id",
            f"{prefix}_name": "name",
            f"{prefix}_ioc": "country",
            f"{prefix}_rank": "atp_rank",
            f"{prefix}_rank_points": "atp_points",
            f"{prefix}_age": "age",
            f"{prefix}_ht": "height",
        }
        wl = "w" if prefix == "winner" else "l"
        for raw in STAT_FIELDS:
            cols[f"{wl}_{raw}"] = raw
        sub = df[["match_idx", "tourney_date", "surface", *cols.keys()]].rename(columns=cols)
        sub["is_winner"] = is_winner
        return sub

    return pd.concat([side("winner", 1), side("loser", 0)], ignore_index=True)


def main() -> None:
    print("[build] loading + cleaning ATP matches ...")
    df = load_and_clean()
    print(f"[build] {len(df):,} matches after cleaning")

    # resolve roster names -> player ids
    name_to_ids = defaultdict(set)
    for col_id, col_name in (("winner_id", "winner_name"), ("loser_id", "loser_name")):
        for pid, pname in zip(df[col_id], df[col_name]):
            name_to_ids[_norm(pname)].add(int(pid))

    # pick, for each name, the id with the most matches (handles rare collisions)
    match_counts = pd.concat([df["winner_id"], df["loser_id"]]).value_counts()
    roster_ids, missing = {}, []
    for name in ROSTER:
        ids = name_to_ids.get(_norm(name))
        if not ids:
            missing.append(name)
            continue
        roster_ids[name] = max(ids, key=lambda i: int(match_counts.get(i, 0)))
    if missing:
        print(f"[build] WARNING: {len(missing)} roster name(s) not found, skipped: {missing}")
    id_set = set(roster_ids.values())
    print(f"[build] resolved {len(roster_ids)} players")

    # Elo (global + grass) and gradient series
    print("[build] computing Elo (chronological pass) ...")
    elo, elo_grass, pre_series = compute_elo(df)

    # career means + games played + latest static row
    long = build_long(df)
    grp = long.groupby("player_id")
    career = grp[list(STAT_FIELDS.keys())].mean()
    win_rate = grp["is_winner"].mean()
    n_games = grp.size()
    latest = (
        long.sort_values(["tourney_date", "match_idx"])
        .groupby("player_id")
        .last()
    )

    players = []
    for name, pid in roster_ids.items():
        rec = {
            "id": int(pid),
            "name": name,
            "country": str(latest.at[pid, "country"]),
            "slug": _slug(name),
            "photo": f"{_slug(name)}.jpg",
            "atp_rank": int(latest.at[pid, "atp_rank"]),
            "atp_points": float(round(latest.at[pid, "atp_points"], 1)),
            "age": float(round(latest.at[pid, "age"], 1)),
            "height": float(latest.at[pid, "height"]),
            "elo": round(float(elo[pid]), 2),
            "elo_grass": round(float(elo_grass[pid]), 2),
            "n_games": int(n_games[pid]),
            "p_win": round(float(win_rate[pid]), 4),
        }
        rec.update(elo_gradients(pre_series.get(pid, []), float(elo[pid])))
        for raw, field in STAT_FIELDS.items():
            rec[field] = round(float(career.at[pid, raw]), 4)
        players.append(rec)

    # order by ATP rank; break ties by Elo (stronger first)
    players.sort(key=lambda p: (p["atp_rank"], -p["elo"]))

    # pairwise head-to-head among roster (sorted-id keys)
    print("[build] computing head-to-head ...")
    both = df[df["winner_id"].isin(id_set) & df["loser_id"].isin(id_set)]
    h2h = {}
    for r in both.itertuples(index=False):
        a, b = int(r.winner_id), int(r.loser_id)
        lo, hi = (a, b) if a < b else (b, a)
        key = f"{lo}:{hi}"
        cell = h2h.setdefault(
            key, {"wins_low": 0, "wins_high": 0, "grass_low": 0, "grass_high": 0}
        )
        winner_is_low = a == lo
        cell["wins_low" if winner_is_low else "wins_high"] += 1
        if r.surface == GRASS:
            cell["grass_low" if winner_is_low else "grass_high"] += 1

    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(os.path.join(OUT_DIR, "photos"), exist_ok=True)
    with open(os.path.join(OUT_DIR, "players.json"), "w", encoding="utf-8") as f:
        json.dump(players, f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT_DIR, "h2h.json"), "w", encoding="utf-8") as f:
        json.dump(h2h, f, ensure_ascii=False, indent=2)

    # sanity: no NaNs
    nan_fields = [
        (p["name"], k) for p in players for k, v in p.items()
        if isinstance(v, float) and np.isnan(v)
    ]
    print(f"[build] wrote {len(players)} players, {len(h2h)} h2h pairs to {OUT_DIR}")
    if nan_fields:
        print(f"[build] WARNING NaNs: {nan_fields}")
    else:
        print("[build] OK - no NaN fields")


if __name__ == "__main__":
    main()
