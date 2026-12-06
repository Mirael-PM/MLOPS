import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


def build_pipeline(features: pd.DataFrame) -> Pipeline:
    numeric_features = features.select_dtypes(include='number').columns.tolist()
    categorical_features = features.select_dtypes(exclude='number').columns.tolist()

    categorical_preprocessor = Pipeline([
        ('imputer', SimpleImputer(strategy='most_frequent')),
        ('encoder', OneHotEncoder(handle_unknown='ignore')),
    ])
    preprocessor = ColumnTransformer([
        ('numeric', SimpleImputer(strategy='median'), numeric_features),
        ('categorical', categorical_preprocessor, categorical_features),
    ])
    return Pipeline([
        ('preprocessor', preprocessor),
        ('model', LinearRegression()),
    ])
