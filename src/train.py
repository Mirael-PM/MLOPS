import os
import pickle
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from dotenv import load_dotenv
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from sklearn.model_selection import train_test_split

from src.data import read_training_data
from src.pipeline import build_pipeline


def main() -> None:
    load_dotenv()
    data = read_training_data()
    features = data.drop(columns=['listing_id', 'snapshot_date', 'price'])
    target = pd.to_numeric(data['price'], errors='raise')
    X_train, X_test, y_train, y_test = train_test_split(
        features, target, test_size=0.2, random_state=42,
    )

    pipeline = build_pipeline(X_train)
    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)
    print(f'Строк в train: {len(X_train)}. Строк в test: {len(X_test)}.')
    print(f'MAE: {mean_absolute_error(y_test, predictions):.2f}')
    print(f'RMSE: {root_mean_squared_error(y_test, predictions):.2f}')

    model_path = Path(os.getenv('MODEL_PATH', 'artifacts/model.pkl'))
    model_path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=model_path.parent) as temp_dir:
        temp_model_path = Path(temp_dir) / model_path.name
        with temp_model_path.open('wb') as model_file:
            pickle.dump(pipeline, model_file, protocol=pickle.HIGHEST_PROTOCOL)
        temp_model_path.replace(model_path)
    print(f'Pipeline сохранён в {model_path}')


if __name__ == '__main__':
    main()
