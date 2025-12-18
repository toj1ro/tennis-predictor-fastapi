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


def get_prediction_service() -> PredictionService:
    return PredictionService()
