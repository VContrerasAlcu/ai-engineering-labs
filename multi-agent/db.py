import os
import psycopg2
from dotenv import load_dotenv

load_dotenv()

def get_conn():
    return psycopg2.connect(
        host="localhost",
        port=5439,
        dbname="gevensoft_ia",
        user="ia_readonly",
        password=os.environ.get("DB_PASSWORD", ""),
    )
