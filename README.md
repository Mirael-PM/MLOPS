# Inside Airbnb

Проект читает данные Inside Airbnb из S3-совместимого хранилища Yandex Cloud далее на этих данных обучается модель, сохраняется модель с преодобработкой далее добавляем API `docker-compose`.

## Чтение данных

Когда файлы появятся в `main`, загрузите проект.

```bash
git clone https://github.com/Mirael-PM/MLOPS.git
cd MLOPS
```

Установите зависимости в окружение, которое используете для ноутбука.

# Контроль зависимостей
requirements - Использовался для первой иттерации и ДЗ 1. В ДЗ 2 подход изменен на pyproject.toml

```bash
python -m pip install --group train --group mlflow
```

Для старата работы можно использовать
```dotenv
POSTGRES_DB=mlflow
POSTGRES_USER=mlflow
POSTGRES_PASSWORD=your_local_password
```

Если `.env` ещё нет, создайте его из шаблона.

Для запуска проекта используйте Makefile
Первый старт
```
make env
```

## Собрать общий билд с нуля
```
conda activate mlops
make freshbuild
```

#### Работа с отдельными частями
Работа с HW1
Собрать сборку
```
make build-hw1
```
Запустить сборку
```
make run-hw1
```
Работа с mlflow
Собрать сборку
```
make install-mlflow
```
Собрать базу данных
```
make run-mlflow-db
```

Укажите выданные `ACCESS_KEY` и `KEY_ID` в локальном `.env`.

Запускайте `01_read_data.ipynb` с рабочей директорией, в которой лежат ноутбук и `.env`. Выполните ячейки сверху вниз. `read_s3_csv` читает CSV напрямую из S3 с помощью `boto3`. В обоих режимах чтения `listing_id` загружается как строка.

Для проверки резервного чтения ноутбук сохраняет тот же CSV в `data/train.csv`, если копии ещё нет. Затем вызов `read_data` с ключом, оканчивающимся на `.missing`, выводит сообщение о переходе на локальный файл и проверяет, что обе таблицы совпадают. Папка `data/` исключена из Git.

## Структура проекта

- `01_read_data.ipynb` проверяет чтение из S3 и переход на локальный CSV.
- `01_training.ipynb` обучает линейную регрессию и считает MAE и RMSE на тесте.
- `02_pipeline.ipynb` объединяет предобработку и регрессию, сохраняет `artifacts/model.pkl` и сравнивает предсказания после загрузки.
- `src/` содержит чтение данных, сборку Pipeline, запуск обучения и FastAPI.
- `Dockerfile.train`, `Dockerfile.api` и `compose.yaml` задают сборку и запуск контейнеров.

## Обучение в Docker

После настройки `.env` запустите сервис `train` из корня проекта.

```bash
docker compose run --rm --build train
```

Контейнер читает данные из S3, обучает Pipeline по тому же разбиению 80/20, выводит MAE и RMSE и завершает работу. Модель сохраняется в `model-artifacts` по пути `/artifacts/model.pkl` и остаётся доступной после удаления контейнера.

## Запуск обучения и API

Соберите и запустите оба сервиса из корня проекта.

```bash
docker compose up --build
```

После успешного завершения `train` сервис `api` загрузит Pipeline из общего тома. Документация API открывается по адресу `http://localhost:8000/docs`.

Пример запроса к `POST /predict`.

```bash
curl --fail-with-body http://localhost:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{
    "latitude": 51.51,
    "longitude": -0.13,
    "accommodates": 2,
    "bathrooms": 1,
    "bedrooms": 1,
    "beds": 1,
    "minimum_nights": 2,
    "neighbourhood_cleansed": "Westminster",
    "property_type": "Entire rental unit",
    "room_type": "Entire home/apt"
  }'
```

Ответ содержит число в поле `prediction`. Признаки `latitude`, `longitude` и `accommodates` обязательны. Для остальных полей можно передать `null` или опустить их, и Pipeline заполнит пропуски.

## Сравнение прогнозов в Streamlit

Из корня репозитория установите зависимости в окружение Python, которое используете для ноутбука и Streamlit. Подготовьте `.env` и каталог для выгрузок.

```bash
python -m pip install --group train --group mlflow --group dashboard
make env
mkdir -p data
```

Укажите в локальном `.env` параметры подключения к PostgreSQL и ключи для источника S3. В `.env.example` указан учебный бакет Yandex Cloud. Запустите PostgreSQL для MLflow.

```bash
make run-mlflow-db
```

Откройте [`03_mlflow.ipynb`](03_mlflow.ipynb) с рабочей директорией в корне репозитория и выполните ячейки сверху вниз. Ноутбук обучит две модели Ridge на одном разбиении, запишет результаты в эксперимент `airbnb-price` и сохранит прогнозы на тестовой выборке в два файла.

| Файл | Модель | Поле загрузки в Streamlit |
| --- | --- | --- |
| `data/baseline_predictions.csv` | Ridge, `alpha=0.1` | Бейзлайн |
| `data/new_preditcions.csv` | Ridge, `alpha=10.0` | Ваша выборка |

В обоих файлах колонка `predictions`. Для загрузки своих CSV также поддерживается имя `prediction`. Файлы в `data/` хранятся локально.

Запустите приложение из того же каталога.

```bash
python -m streamlit run src/streamlit_app.py
```

Откройте `http://localhost:8501` и загрузите оба CSV. Приложение покажет число объектов, среднее, медиану, минимум и максимум, а также сравнит распределения на гистограмме и диаграмме размаха. Ниже отображаются MAE и RMSE запусков из MLflow.