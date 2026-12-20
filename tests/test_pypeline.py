from math import isfinite
import pandas as pd
from src.pipeline import build_pipeline
import pickle
import pytest

def test_pipline_missing_values():
    X_train = pd.DataFrame({
        "accomodates": [1, 2, 4],
        "bathrooms": [1.0, None, 2.0],
        "room_type": ["Private room", "Private room", "Entire home/apt"],
    })
    y_train = [80.0, 100.0, 180.0]

    X_test = pd.DataFrame({
        "accomodates": [2, 3],
        "bathrooms": [None, 1.0],
        "room_type": ["Private room", "Shared room"],
    })

    pipeline = build_pipeline(X_train)
    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)

    assert len(predictions) == len(X_test)
    assert all(isfinite(value) for value in predictions)

def test_pipeline_preserve_predictions_after_loading(tmp_path):
    X = pd.DataFrame({
        "accomodates": [1, 2, 4],
        "room_type": ["Private room", "Private room", "Entire home/apt"],
    })
    y = [80.0, 100.0, 180.0]
    pipeline = build_pipeline(X).fit(X, y)

    sample = pd.DataFrame({
        "accomodates": [2, 3],
        "room_type": ["Private room", "Entire home/apt"],
    })
    expected = pipeline.predict(sample)

    model_path = tmp_path / "model.pkl"
    with model_path.open("wb") as f:
        pickle.dump(pipeline, f)

    with model_path.open("rb") as f:
        loaded_pipeline = pickle.load(f)

    assert loaded_pipeline.predict(sample) == pytest.approx(expected)
