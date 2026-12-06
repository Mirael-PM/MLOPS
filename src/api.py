import os
import pickle
from pathlib import Path

import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, FiniteFloat


class ListingFeatures(BaseModel):
    model_config = ConfigDict(extra='forbid')

    latitude: FiniteFloat
    longitude: FiniteFloat
    accommodates: int
    bathrooms: FiniteFloat | None = None
    bedrooms: FiniteFloat | None = None
    beds: FiniteFloat | None = None
    minimum_nights: FiniteFloat | None = None
    neighbourhood_cleansed: str | None = None
    property_type: str | None = None
    room_type: str | None = None


class PricePrediction(BaseModel):
    prediction: FiniteFloat


def create_app() -> FastAPI:
    model_path = Path(os.getenv('MODEL_PATH', 'artifacts/model.pkl'))
    with model_path.open('rb') as model_file:
        pipeline = pickle.load(model_file)

    app = FastAPI(title='Inside Airbnb Price Prediction')

    @app.post('/predict')
    def predict(listing: ListingFeatures) -> PricePrediction:
        features = pd.DataFrame(
            [listing.model_dump(exclude_none=True)],
            columns=list(ListingFeatures.model_fields),
        )
        prediction = pipeline.predict(features)[0]
        return PricePrediction(prediction=float(prediction))

    return app
