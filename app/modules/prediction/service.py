import os
import joblib
import numpy as np
from typing import Tuple, List


class PredictionService:
    _instance = None
    _model = None
    _scaler = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        base_dir = os.path.dirname(__file__)
        model_path = os.path.join(base_dir, 'logreg_model', 'model.pkl')
        scaler_path = os.path.join(base_dir, 'logreg_model', 'scaler.pkl')

        if os.path.exists(model_path) and os.path.exists(scaler_path):
            self._model = joblib.load(model_path)
            self._scaler = joblib.load(scaler_path)
        else:
            raise FileNotFoundError(f"Model files not found: {model_path}, {scaler_path}")

    def predict(self, features: List[float]) -> Tuple[int, float, float, float]:
        if self._model is None:
            raise RuntimeError("Model not loaded")

        features_array = np.array([features])
        features_scaled = self._scaler.transform(features_array)

        prediction = self._model.predict(features_scaled)[0]
        probabilities = self._model.predict_proba(features_scaled)[0]

        player1_prob = probabilities[1]
        player2_prob = probabilities[0]
        predicted_winner = 1 if prediction == 1 else 2
        win_probability = player1_prob if predicted_winner == 1 else player2_prob

        return predicted_winner, win_probability, player1_prob, player2_prob

    def _proba_p1(self, features: List[float]) -> float:
        """Raw P(player1 wins) for a single feature ordering."""
        if self._model is None:
            raise RuntimeError("Model not loaded")
        scaled = self._scaler.transform(np.array([features]))
        return float(self._model.predict_proba(scaled)[0][1])

    def predict_symmetric(
        self, features_ab: List[float], features_ba: List[float]
    ) -> Tuple[int, float, float, float]:
        """Order-invariant prediction. The model isn't perfectly antisymmetric
        (constant features best_of/draw_size + intercept create a P1/P2 bias), so
        for near-even matchups the favorite could flip when players are swapped.
        Averaging both orderings guarantees P(A) = 1 - P(B) regardless of slot.

        features_ab = diffs for (A, B); features_ba = diffs for (B, A).
        """
        p1_ab = self._proba_p1(features_ab)        # P(A wins) with A as player1
        p1_ba = self._proba_p1(features_ba)        # P(B wins) with B as player1
        p1 = (p1_ab + (1.0 - p1_ba)) / 2.0          # symmetric P(A wins)
        p2 = 1.0 - p1
        predicted_winner = 1 if p1 >= p2 else 2
        return predicted_winner, max(p1, p2), p1, p2


def get_prediction_service() -> PredictionService:
    return PredictionService()
