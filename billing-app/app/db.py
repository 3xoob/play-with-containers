import os

import psycopg2
from dotenv import load_dotenv

load_dotenv()


def get_connection():
    db_host = os.getenv("BILLING_DB_HOST")
    db_port = os.getenv("BILLING_DB_PORT")
    db_name = os.getenv("BILLING_DB_NAME")
    db_user = os.getenv("BILLING_DB_USER")
    db_password = os.getenv("BILLING_DB_PASSWORD")

    if not all([db_host, db_port, db_name, db_user, db_password]):
        raise RuntimeError("Missing required billing database environment variables")

    return psycopg2.connect(
        host=db_host,
        port=db_port,
        dbname=db_name,
        user=db_user,
        password=db_password,
    )


def init_db():
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS orders (
                    id SERIAL PRIMARY KEY,
                    user_id VARCHAR(255) NOT NULL,
                    number_of_items INTEGER NOT NULL,
                    total_amount NUMERIC(12, 2) NOT NULL
                );
                """
            )
            conn.commit()


def insert_order(user_id, number_of_items, total_amount):
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO orders (user_id, number_of_items, total_amount)
                VALUES (%s, %s, %s);
                """,
                (str(user_id), int(number_of_items), float(total_amount)),
            )
            conn.commit()
