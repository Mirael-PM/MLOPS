import altair as alt
import mlflow
import pandas as pd
import streamlit as st

from handlers.db import get_db_uri


def read_predictions(uploaded_file, label):
    try:
        frame = pd.read_csv(
            uploaded_file, dtype={"prediction": "string", "predictions": "string"}
        )
    except (pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeDecodeError):
        st.error(f"{label}. Не удалось прочитать CSV.")
        st.stop()

    column = "prediction" if "prediction" in frame.columns else "predictions"
    if column not in frame.columns:
        st.error(f"{label}. Нужна колонка prediction или predictions.")
        st.stop()

    values = pd.to_numeric(frame[column], errors="coerce")
    if values.empty or values.isna().any() or values.isin([float("inf"), -float("inf")]).any():
        st.error(f"{label}. Нужны числовые прогнозы без пропусков и бесконечных значений.")
        st.stop()

    return values.astype(float)


st.title("Анализ предсказаний MLFlow")
baseline_file = st.file_uploader("Бейзлайн", type="csv")
new_file = st.file_uploader("Ваша выборка", type="csv")

if baseline_file is None or new_file is None:
    st.info("Загрузите оба CSV с колонкой prediction или predictions.")
    st.stop()

baseline_values = read_predictions(baseline_file, "Бейзлайн")
new_values = read_predictions(new_file, "Новая выборка")

statistics = {
    "count": "Объектов",
    "mean": "Среднее",
    "median": "Медиана",
    "min": "Минимум",
    "max": "Максимум",
}
stats = pd.DataFrame(
    {
        "Бейзлайн": baseline_values.agg(list(statistics)),
        "Новая выборка": new_values.agg(list(statistics)),
    }
).rename(index=statistics)

st.subheader("Статистика прогнозов")
st.dataframe(stats.round(2))

distribution_data = pd.concat(
    [
        pd.DataFrame({"prediction": baseline_values, "sample": "Бейзлайн"}),
        pd.DataFrame({"prediction": new_values, "sample": "Новая выборка"}),
    ],
    ignore_index=True,
)
sample_order = ["Бейзлайн", "Новая выборка"]
sample_colors = alt.Scale(domain=sample_order, range=["#3478C0", "#CB7025"])

histogram = (
    alt.Chart(distribution_data)
    .transform_bin(["bin_start", "bin_end"], "prediction", bin=alt.Bin(maxbins=30))
    .transform_aggregate(count="count()", groupby=["bin_start", "bin_end", "sample"])
    .transform_joinaggregate(total="sum(count)", groupby=["sample"])
    .transform_calculate(share="datum.count / datum.total")
    .mark_bar(opacity=0.55)
    .encode(
        x=alt.X("bin_start:Q", bin="binned", title="Прогноз цены"),
        x2="bin_end:Q",
        y=alt.Y("share:Q", title="Доля объектов", axis=alt.Axis(format="%"), stack=None),
        color=alt.Color("sample:N", title="Выборка", scale=sample_colors),
        tooltip=[
            alt.Tooltip("sample:N", title="Выборка"),
            alt.Tooltip("bin_start:Q", title="Нижняя граница", format=".2f"),
            alt.Tooltip("bin_end:Q", title="Верхняя граница", format=".2f"),
            alt.Tooltip("count:Q", title="Объектов"),
            alt.Tooltip("share:Q", title="Доля объектов", format=".1%"),
        ],
    )
    .properties(height=280)
)
st.subheader("Распределение прогнозов")
st.altair_chart(histogram, width="stretch")

boxplot = (
    alt.Chart(distribution_data)
    .mark_boxplot(size=32)
    .encode(
        x=alt.X("prediction:Q", title="Прогноз цены"),
        y=alt.Y("sample:N", title=None, sort=sample_order),
        color=alt.Color("sample:N", scale=sample_colors, legend=None),
    )
    .properties(height=120)
)
st.subheader("Медиана и разброс прогнозов")
st.altair_chart(boxplot, width="stretch")

mlflow.set_tracking_uri(get_db_uri())

runs = mlflow.search_runs(
    experiment_names=["airbnb-price"],
    filter_string="attributes.status = 'FINISHED'"
)

if runs.empty:
    st.info("Пока нет запусков")
    st.stop()

runs["params.alpha"] = pd.to_numeric(runs["params.alpha"], errors="coerce")

latest_runs = (
    runs.dropna(subset=["params.alpha"])
    .sort_values("start_time", ascending=False)
    .drop_duplicates(subset=["params.alpha"], keep="first")
)

columns = {
    "tags.mlflow.runName": "Запуск",
    "params.alpha": "Alpha",
    "metrics.mae": "MAE",
    "metrics.rmse": "RMSE",
}

table = (
    latest_runs.reindex(columns=list(columns))
    .rename(columns=columns)
    .sort_values("Alpha")
    .round({"MAE": 2, "RMSE": 2})
)
st.dataframe(table, hide_index=True)

chart_data = table.assign(Alpha=table["Alpha"].astype(str))
mae_col, rmse_col = st.columns(2)
with mae_col:
    st.subheader("MAE")
    st.bar_chart(chart_data, x="Alpha", y="MAE")

with rmse_col:
    st.subheader("RMSE")
    st.bar_chart(chart_data, x="Alpha", y="RMSE")
