
import snowflake.connector

from datetime import date, datetime
from decimal import Decimal

from backend.config import SNOWFLAKE_CONFIG


def get_connection():
    return snowflake.connector.connect(
        **SNOWFLAKE_CONFIG
    )


def serialize(value):
    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def execute_query(sql, params=None, max_rows=1000):
    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(sql, params)

        columns = [
            column[0].lower()
            for column in cursor.description
        ]

        rows = cursor.fetchmany(max_rows)

        return [
            {
                column: serialize(value)
                for column, value in zip(columns, row)
            }
            for row in rows
        ]

    finally:
        cursor.close()
        connection.close()
