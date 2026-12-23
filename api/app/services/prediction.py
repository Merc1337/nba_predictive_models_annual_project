import math
from pathlib import Path

import numpy as np
from catboost import CatBoostRegressor

from app.services.preprocessing import SUPPORTED_FEATURES


class PredictionService:
    def __init__(self, model_path: Path) -> None:
        self._model = CatBoostRegressor()
        self._model.load_model(str(model_path))
        self.feature_names = tuple(self._model.feature_names_ or ())
        if len(self.feature_names) != len(SUPPORTED_FEATURES) or set(self.feature_names) != SUPPORTED_FEATURES:
            raise ValueError("Model features do not match the supported final CraftedPM model")

    @property
    def tree_count(self) -> int:
        return int(self._model.tree_count_)

    def predict(self, features: dict[str, float | None]) -> float:
        row = [
            np.nan if features[name] is None else float(features[name])
            for name in self.feature_names
        ]
        values = np.asarray([row], dtype=np.float64)
        prediction = float(self._model.predict(values)[0])
        if not math.isfinite(prediction):
            raise RuntimeError("Model returned a non-finite prediction")
        return prediction
