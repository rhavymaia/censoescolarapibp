from collections.abc import Iterator

import psycopg2

from censoescolarapi.helpers.environment import environment

DATABASE_NAME = environment.get("DB_NAME")
DATABASE_HOST = environment.get("DB_HOST")
DATABASE_PORT = environment.get("DB_PORT")
DATABASE_USER = environment.get("DB_USER")
DATABASE_PASSWORD = environment.get("DB_PASSWORD")


def get_connection():
    return psycopg2.connect(
        database=DATABASE_NAME, user=DATABASE_USER, password=DATABASE_PASSWORD,
        host=DATABASE_HOST, port=DATABASE_PORT)


class Database:
    """Conexão por requisição, aberta só no primeiro uso (substitui o flask.g)."""

    def __init__(self):
        self._connection = None

    @property
    def connection(self):
        if self._connection is None:
            self._connection = get_connection()
        return self._connection

    def close(self):
        if self._connection is not None:
            self._connection.close()
            self._connection = None


def get_db() -> Iterator[Database]:
    """Dependência do FastAPI: fecha a conexão ao fim da requisição (substitui o teardown_appcontext)."""
    db = Database()
    try:
        yield db
    finally:
        db.close()
