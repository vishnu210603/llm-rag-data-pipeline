
from datetime import date, datetime
from decimal import Decimal

from backend.config import get_snowflake_config


def serialize_value(value):

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def execute_query(sql, params=None, max_rows=1000):

    import snowflake.connector

    connection = None
    cursor = None

    try:

        connection = snowflake.connector.connect(
            **get_snowflake_config()
        )

        cursor = connection.cursor()

        cursor.execute("USE SECONDARY ROLES NONE")

        if params is not None:
            cursor.execute(sql, params)
        else:
            cursor.execute(sql)

        if cursor.description is None:
            return []

        columns = [
            column[0].lower()
            for column in cursor.description
        ]

        rows = cursor.fetchmany(max_rows)

        return [
            {
                column: serialize_value(value)
                for column, value in zip(columns, row)
            }
            for row in rows
        ]

    finally:

        try:

            if cursor is not None:
                cursor.close()

        finally:

            if connection is not None:
                connection.close()
