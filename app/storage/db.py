import os
import psycopg
from psycopg.rows import dict_row

def connect():
    url = '' #подключение к бд
    return psycopg.connect(url, row_factory=dict_row)