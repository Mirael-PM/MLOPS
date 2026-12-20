import pickle

from fastapi.testclient import TestClient

from src.api import create_app

class FixedPriceModel:
    def predict(self, features):
        return [123.45]

def test_predict_returns_price(tmp_path, monkeypatch):
    model_path = tmp_path / "model.plk"
    with model_path.open("wb") as f:
        pickle.dump(FixedPriceModel(), f)

    monkeypatch.setenv("MODEL_PATH", str(model_path))

    with TestClient(create_app()) as client:
        response = client.post(
            "/predict",
            json={
                "latitude": 51.51,
                "longitude": -0.123,
                "accommodates": 2,
            }
        )
    assert response.status_code == 200
    assert response.json() == {"prediction": 123.45}