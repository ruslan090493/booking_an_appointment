import os
import psycopg
from psycopg.rows import dict_row


def connect():
    url = os.environ['DATABASE_URL'] #подключение к бд
    return psycopg.connect(url, row_factory=dict_row)