
# import json

# import sqlglot
# from sqlglot import exp

# from backend.config import get_llm_client, GROQ_MODEL
# from backend.database import execute_query


# SCHEMA = """
# FCT_ORDERS(
#     order_id, order_date, customer_id,
#     restaurant_id, city, cuisine,
#     payment_method, order_status, is_delivered,
#     sales_amount, discount, delivery_fee,
#     gst, customer_rating, delivery_time_min
# )

# DIM_RESTAURANT(
#     restaurant_id, restaurant_name,
#     city, cuisine, rating, cost_for_two
# )

# DIM_CUSTOMER(
#     customer_id, customer_name,
#     age, age_segment, gender, city
# )

# MART_DAILY_CITY_REVENUE(
#     order_date, city, orders,
#     cancel_rate, gmv, aov
# )

# MART_RESTAURANT_PERFORMANCE(
#     restaurant_id, restaurant_name,
#     city, cuisine, orders, revenue,
#     avg_customer_rating, cancel_rate
# )

# MART_DELIVERY_SLA(
#     city, order_hour, delivered_orders,
#     p50_delivery_min, late_rate
# )
# """

# ALLOWED_TABLES = {
#     "FCT_ORDERS",
#     "DIM_RESTAURANT",
#     "DIM_CUSTOMER",
#     "MART_DAILY_CITY_REVENUE",
#     "MART_RESTAURANT_PERFORMANCE",
#     "MART_DELIVERY_SLA"
# }

# SYSTEM_PROMPT = f"""
# You are an expert business data analyst
# specializing in Snowflake SQL.

# Available tables:
# {SCHEMA}

# Rules:
# 1. Generate exactly one read-only SELECT query.
# 2. Use only the supplied tables and columns.
# 3. Use unqualified table names.
# 4. Use Snowflake-compatible SQL.
# 5. GMV represents delivered order revenue.
# 6. Return aggregated results where appropriate.
# 7. Do not return customer names or customer IDs.
# 8. Limit results to 100 rows.
# 9. Never generate DDL or DML statements.
# 10. If the question cannot be answered using the
#     schema, return an error instead of inventing SQL.

# Return JSON only:
# {{
#     "sql": "SELECT ...",
#     "title": "Short result title",
#     "chart_type": "bar|line|table|metric",
#     "error": null
# }}
# """


# def generate_sql(question):
#     client = get_llm_client()

#     response = client.chat.completions.create(
#         model=GROQ_MODEL,
#         temperature=0,
#         response_format={"type": "json_object"},
#         messages=[
#             {
#                 "role": "system",
#                 "content": SYSTEM_PROMPT
#             },
#             {
#                 "role": "user",
#                 "content": question
#             }
#         ]
#     )

#     result = json.loads(
#         response.choices[0].message.content
#     )

#     if result.get("error"):
#         raise ValueError(
#             "Question cannot be answered using the schema."
#         )

#     return result


# def validate_sql(sql):
#     statements = sqlglot.parse(
#         sql,
#         read="snowflake"
#     )

#     if len(statements) != 1:
#         raise ValueError("Only one query is allowed.")

#     query = statements[0]

#     if not isinstance(query, exp.Select):
#         raise ValueError("Only SELECT queries are allowed.")

#     forbidden = {
#         "Insert", "Update", "Delete", "Drop",
#         "Create", "Alter", "Merge", "Command",
#         "Copy", "Grant", "Revoke", "Into",
#         "Execute", "Transaction"
#     }

#     for node in query.walk():
#         if type(node).__name__ in forbidden:
#             raise ValueError("Unsafe SQL detected.")

#         if isinstance(node, exp.Anonymous):
#             raise ValueError(
#                 "Unrecognized SQL function is not allowed."
#             )

#     cte_names = {
#         cte.alias_or_name.upper()
#         for cte in query.find_all(exp.CTE)
#     }

#     for table in query.find_all(exp.Table):
#         if not isinstance(table.this, exp.Identifier):
#             raise ValueError("Invalid table reference.")

#         if table.catalog or table.db:
#             raise ValueError(
#                 "Qualified table names are not allowed."
#             )

#         if table.name.upper() not in (
#             ALLOWED_TABLES | cte_names
#         ):
#             raise ValueError("Unauthorized table.")

#     # Enforce a maximum of 100 rows while preserving
# # smaller limits explicitly requested by the user.

# MAX_ROWS = 100

# existing_limit = query.args.get("limit")

# if existing_limit is None:
#     query = query.limit(MAX_ROWS)

# else:
#     limit_expression = existing_limit.expression

#     if (
#         isinstance(limit_expression, exp.Literal)
#         and limit_expression.is_int
#     ):
#         requested_limit = int(limit_expression.this)

#         if requested_limit < 0:
#             raise ValueError("Invalid query limit")

#         query = query.limit(
#             min(requested_limit, MAX_ROWS)
#         )

#         else:
#         raise ValueError("Unsupported query limit")

#     return query.sql(dialect="snowflake")


# def detect_chart_columns(rows):
#     if not rows:
#         return None, None

#     numeric_columns = [
#         key for key, value in rows[0].items()
#         if isinstance(value, (int, float))
#         and not isinstance(value, bool)
#     ]

#     categorical_columns = [
#         key for key, value in rows[0].items()
#         if isinstance(value, str)
#     ]

#     x_key = (
#         categorical_columns[0]
#         if categorical_columns else None
#     )

#     y_key = (
#         numeric_columns[0]
#         if numeric_columns else None
#     )

#     return x_key, y_key


# def answer_question(question):
#     generated = generate_sql(question)

#     sql = validate_sql(generated["sql"])

#     rows = execute_query(sql, max_rows=100)

#     x_key, y_key = detect_chart_columns(rows)

#     chart_type = generated.get(
#         "chart_type", "table"
#     )

#     if chart_type not in {
#         "bar", "line", "table", "metric"
#     }:
#         chart_type = "table"

#     if not x_key or not y_key:
#         if chart_type in {"bar", "line"}:
#             chart_type = "table"

#     if not rows:
#         answer = "No matching records were found."

#     elif len(rows) == 1 and len(rows[0]) == 1:
#         key, value = next(iter(rows[0].items()))
#         answer = f"{key.replace('_', ' ').title()}: {value}"

#     else:
#         answer = (
#             f"Retrieved {len(rows)} result rows "
#             "for your business query."
#         )

#     return {
#         "type": "sql",
#         "question": question,
#         "answer": answer,
#         "title": generated.get("title", "Query results"),
#         "sql": sql,
#         "data": rows,
#         "row_count": len(rows),
#         "chart": {
#             "type": chart_type,
#             "x_key": x_key,
#             "y_key": y_key
#         }
#     }



import json
import logging

import sqlglot
from sqlglot import exp

from backend.config import get_llm_client, GROQ_MODEL
from backend.database import execute_query


logger = logging.getLogger(__name__)

MAX_ROWS = 100

SCHEMA = """
FCT_ORDERS(
    order_id, order_date, customer_id,
    restaurant_id, city, cuisine,
    payment_method, order_status, is_delivered,
    sales_amount, discount, delivery_fee,
    gst, customer_rating, delivery_time_min
)

DIM_RESTAURANT(
    restaurant_id, restaurant_name,
    city, cuisine, rating, cost_for_two
)

DIM_CUSTOMER(
    customer_id, customer_name,
    age, age_segment, gender, city
)

MART_DAILY_CITY_REVENUE(
    order_date, city, orders,
    cancel_rate, gmv, aov
)

MART_RESTAURANT_PERFORMANCE(
    restaurant_id, restaurant_name,
    city, cuisine, orders, revenue,
    avg_customer_rating, cancel_rate
)

MART_DELIVERY_SLA(
    city, order_hour, delivered_orders,
    p50_delivery_min, late_rate
)
"""

ALLOWED_TABLES = {
    "FCT_ORDERS",
    "DIM_RESTAURANT",
    "DIM_CUSTOMER",
    "MART_DAILY_CITY_REVENUE",
    "MART_RESTAURANT_PERFORMANCE",
    "MART_DELIVERY_SLA"
}

SYSTEM_PROMPT = f"""
You are an expert business data analyst
specializing in Snowflake SQL.

AVAILABLE DATABASE SCHEMA:

{SCHEMA}

SQL RULES:

1. Generate exactly one read-only SELECT query.
2. Use only the supplied tables and columns.
3. Use unqualified table names.
4. Use Snowflake-compatible SQL.
5. Return aggregated results where appropriate.
6. Do not return customer names or customer IDs.
7. Never generate DDL or DML statements.
8. Never invent tables or columns.
9. Do not use SELECT *.
10. Never return more than 100 rows.
11. Use meaningful column aliases.
12. If the question cannot be answered using the
    schema, return an error instead of inventing SQL.

BUSINESS METRIC DEFINITIONS:

- Revenue and GMV represent delivered order revenue.
- Calculate revenue using SUM(sales_amount)
  with is_delivered = TRUE.
- Total orders include all order statuses unless
  the user specifies otherwise.
- Average order value is AVG(sales_amount)
  for delivered orders.
- Cancellation rate is cancelled orders divided
  by total orders, multiplied by 100.
- Delivery time analysis should use delivered orders.
- Use FCT_ORDERS when calculating metrics directly
  from individual orders.

RANKING AND LIMIT RULES:

- Top N records must use LIMIT N.
- Bottom N records must use LIMIT N.
- If the user asks for top or best-performing
  entities without a number, default to LIMIT 10.
- Top-performing entities require ORDER BY DESC.
- Bottom-performing entities require ORDER BY ASC.
- Aggregate the requested metric before ranking.
- Group only by the requested business dimensions.
- Exclude NULL dimension values from rankings.
- Preserve the requested limit up to 100 rows.

CHART SELECTION:

- bar: comparisons between cities, cuisines,
  restaurants or other categories.
- line: chronological trends.
- metric: single aggregated value.
- table: detailed or multidimensional results.

EXAMPLE 1:

Question:
Show the top 5 cities by revenue.

SQL:
SELECT
    city,
    SUM(sales_amount) AS revenue
FROM FCT_ORDERS
WHERE is_delivered = TRUE
    AND city IS NOT NULL
GROUP BY city
ORDER BY revenue DESC
LIMIT 5

EXAMPLE 2:

Question:
Show the top 3 cuisines by revenue.

SQL:
SELECT
    cuisine,
    SUM(sales_amount) AS revenue
FROM FCT_ORDERS
WHERE is_delivered = TRUE
    AND cuisine IS NOT NULL
GROUP BY cuisine
ORDER BY revenue DESC
LIMIT 3

EXAMPLE 3:

Question:
What is the overall cancellation rate?

SQL:
SELECT
    ROUND(
        100.0 * COUNT_IF(
            LOWER(order_status) IN ('cancelled', 'canceled')
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS cancellation_rate
FROM FCT_ORDERS

EXAMPLE 4:

Question:
Show the daily revenue trend.

SQL:
SELECT
    order_date,
    SUM(gmv) AS revenue
FROM MART_DAILY_CITY_REVENUE
GROUP BY order_date
ORDER BY order_date DESC
LIMIT 100

RETURN JSON ONLY:

{{
    "sql": "SELECT ...",
    "title": "Short result title",
    "chart_type": "bar|line|table|metric",
    "error": null
}}

If the question cannot be answered, return:

{{
    "sql": null,
    "title": null,
    "chart_type": "table",
    "error": "Reason the question cannot be answered"
}}
"""


def generate_sql(question):
    client = get_llm_client()

    response = client.chat.completions.create(
        model=GROQ_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": question
            }
        ]
    )

    result = json.loads(
        response.choices[0].message.content
    )

    if not isinstance(result, dict):
        raise ValueError("Invalid model response.")

    if result.get("error"):
        raise ValueError(
            "Question cannot be answered using the schema."
        )

    if not isinstance(result.get("sql"), str):
        raise ValueError("No valid SQL was generated.")

    logger.info("Generated SQL: %s", result["sql"])

    return result


def validate_sql(sql):
    try:
        statements = sqlglot.parse(
            sql,
            read="snowflake"
        )
    except sqlglot.errors.ParseError as exc:
        raise ValueError("Invalid SQL syntax.") from exc

    if len(statements) != 1:
        raise ValueError("Only one query is allowed.")

    query = statements[0]

    if not isinstance(query, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    forbidden = {
        "Insert", "Update", "Delete", "Drop",
        "Create", "Alter", "Merge", "Command",
        "Copy", "Grant", "Revoke", "Into",
        "Execute", "Transaction"
    }

    for node in query.walk():
        if type(node).__name__ in forbidden:
            raise ValueError("Unsafe SQL detected.")

        if isinstance(node, exp.Anonymous):
            raise ValueError(
                "Unrecognized SQL function is not allowed."
            )

    cte_names = {
        cte.alias_or_name.upper()
        for cte in query.find_all(exp.CTE)
    }

    for table in query.find_all(exp.Table):

        if not isinstance(table.this, exp.Identifier):
            raise ValueError("Invalid table reference.")

        if table.catalog or table.db:
            raise ValueError(
                "Qualified table names are not allowed."
            )

        if table.name.upper() not in (
            ALLOWED_TABLES | cte_names
        ):
            raise ValueError("Unauthorized table.")

    # Preserve existing limits while enforcing
    # a maximum of 100 result rows.

    existing_limit = query.args.get("limit")

    if existing_limit is None:

        query = query.limit(MAX_ROWS)

    else:

        limit_expression = existing_limit.expression

        if (
            isinstance(limit_expression, exp.Literal)
            and limit_expression.is_int
        ):

            requested_limit = int(limit_expression.this)

            if requested_limit < 0:
                raise ValueError("Invalid query limit.")

            query = query.limit(
                min(requested_limit, MAX_ROWS)
            )

        else:
            raise ValueError("Unsupported query limit.")

    validated_sql = query.sql(dialect="snowflake")

    logger.info("Validated SQL: %s", validated_sql)

    return validated_sql


def detect_chart_columns(rows):

    if not rows:
        return None, None

    numeric_columns = [
        key
        for key, value in rows[0].items()
        if isinstance(value, (int, float))
        and not isinstance(value, bool)
    ]

    categorical_columns = [
        key
        for key, value in rows[0].items()
        if isinstance(value, str)
    ]

    x_key = (
        categorical_columns[0]
        if categorical_columns else None
    )

    y_key = (
        numeric_columns[0]
        if numeric_columns else None
    )

    return x_key, y_key


def format_value(key, value):

    if value is None:
        return "N/A"

    if not isinstance(value, (int, float)):
        return str(value)

    key = key.lower()

    if any(
        word in key
        for word in ["revenue", "gmv", "sales_amount"]
    ):

        if abs(value) >= 10000000:
            return f"₹{value / 10000000:,.2f} Cr"

        if abs(value) >= 100000:
            return f"₹{value / 100000:,.2f} Lakh"

        return f"₹{value:,.2f}"

    if key == "aov":
        return f"₹{value:,.2f}"

    if "rate" in key or "percentage" in key:
        return f"{value:,.2f}%"

    if "delivery_min" in key or "time_min" in key:
        return f"{value:,.2f} minutes"

    if isinstance(value, int):
        return f"{value:,}"

    return f"{value:,.2f}"


def generate_summary(question, rows, x_key, y_key):

    if not rows:
        return "No matching records were found."

    if len(rows) == 1 and len(rows[0]) == 1:

        key, value = next(iter(rows[0].items()))

        label = key.replace("_", " ").title()

        return (
            f"**{label}:** "
            f"{format_value(key, value)}"
        )

    if x_key and y_key:

        valid_rows = [
            row for row in rows
            if isinstance(row.get(y_key), (int, float))
            and not isinstance(row.get(y_key), bool)
        ]

        if valid_rows:

            highest = max(
                valid_rows,
                key=lambda row: row[y_key]
            )

            lowest = min(
                valid_rows,
                key=lambda row: row[y_key]
            )

            metric = y_key.replace("_", " ").title()
            dimension = x_key.replace("_", " ").title()

            summary = [
                f"The analysis returned "
                f"**{len(rows)} records**.",
                "",
                "### Key findings",
                "",
                f"- Highest {metric.lower()}: "
                f"**{highest.get(x_key)}** — "
                f"**{format_value(y_key, highest[y_key])}**."
            ]

            if len(valid_rows) > 1:

                summary.append(
                    f"- Lowest {metric.lower()} "
                    f"among returned records: "
                    f"**{lowest.get(x_key)}** — "
                    f"**{format_value(y_key, lowest[y_key])}**."
                )

            summary.extend([
                "",
                f"The chart below compares "
                f"{metric.lower()} across the "
                f"returned {dimension.lower()} values."
            ])

            return "\n".join(summary)

    return (
        f"Retrieved **{len(rows)} records** "
        "for your business query. "
        "Explore the detailed results below."
    )


def answer_question(question):

    generated = generate_sql(question)

    sql = validate_sql(generated["sql"])

    try:
        rows = execute_query(
            sql,
            max_rows=MAX_ROWS
        )
    except Exception:
        logger.exception("Snowflake query execution failed.")
        raise

    x_key, y_key = detect_chart_columns(rows)

    chart_type = generated.get(
        "chart_type", "table"
    )

    if chart_type not in {
        "bar", "line", "table", "metric"
    }:
        chart_type = "table"

    if not x_key or not y_key:
        if chart_type in {"bar", "line"}:
            chart_type = "table"

    # Display chronological charts in ascending order.
    if chart_type == "line" and x_key:
        if "date" in x_key.lower():
            rows = sorted(
                rows,
                key=lambda row: str(row.get(x_key) or "")
            )

    answer = generate_summary(
        question,
        rows,
        x_key,
        y_key
    )

    return {
        "type": "sql",
        "question": question,
        "answer": answer,
        "title": (
            generated.get("title")
            or "Query results"
        ),
        "sql": sql,
        "data": rows,
        "row_count": len(rows),
        "chart": {
            "type": chart_type,
            "x_key": x_key,
            "y_key": y_key
        }
    }
