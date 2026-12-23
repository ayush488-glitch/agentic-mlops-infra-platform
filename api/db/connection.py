import os
from pathlib import Path
import psycopg

container = bool(os.getenv("CONTAINER"))


def db():
    password = (
        os.environ["DB_PASSWORD"]
        if container
        else Path(".local/db").read_text().strip()
    )
    return psycopg.connect(
        host="db" if container else "127.0.0.1",
        port=5432 if container else 55435,
        user="postgres",
        password=password,
    )
