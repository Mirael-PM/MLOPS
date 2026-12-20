from gettext import pgettext
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
from dotenv import load_dotenv
import psycopg
from sqlalchemy import URL

load_dotenv()

def get_pg_connection() -> psycopg.Connection:
    return psycopg.connect(
        host="127.0.0.1",
        port=5435,
        user=os.environ["POSTGRES_USER"],
        dbname=os.environ["POSTGRES_DB"],
        password=os.environ["POSTGRES_PASSWORD"],
    )

def get_db_uri() -> str:
    url = URL.create(
        drivername="postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=5435,
        database=os.environ["POSTGRES_DB"],
    )
    return url.render_as_string(hide_password=False)