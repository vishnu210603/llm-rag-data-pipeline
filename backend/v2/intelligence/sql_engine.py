from backend.v2.intelligence.metric_engine import metric_engine

import json
import time
import re

from backend.v2.llm.gateway import get_gateway
from backend.v2.config import (
    GROQ_MODEL
)
from backend.v2.connectors.registry import registry
from backend.v2.semantic.catalog import catalog
from backend.v2.intelligence.sql_validator import (
    validator,
    SQLValidationError
)


class DynamicSQLEngine:

    name = "execute_sql"

    def __init__(self):
        self.database = registry.get("duckdb")
        self.max_attempts = 3

    def extract_sql(self, content):

        content = content.strip()

        content = re.sub(
            r"^```(?:sql)?\s*",
            "",
            content,
            flags=re.IGNORECASE
        )

        content = re.sub(
            r"\s*```$",
            "",
            content
        )

        return content.strip()

    def generate_sql(self, question, feedback=None):

        context = catalog.get_llm_context()

        system_prompt = f"""
You are an expert business analytics SQL engine.

Generate exactly one DuckDB SELECT query.
Return SQL only. Do not use Markdown.

{context}

GENERAL RULES:

- Return aggregated analytical results.
- Revenue means delivered-order sales amount.
- Do not return individual review comments.
- Do not return individual transaction records.
- Do not invent missing data.
- Use SUM(customer_count) for customer counts.
- Do not join aggregated customer demographics
  with individual orders.
- Review enrichment is incomplete.
- Cast enriched review_id using TRY_CAST AS INTEGER
  when joining it to api_reviews.
- Use api_fct_orders for exact median delivery time.
- Use LIMIT 100 or less.
- Do not use external files or table functions.
- Historical data is not live transactional data.
- Use deterministic secondary sorting for rankings.

METRIC ACCURACY:

1. Cancellation rates must be percentages from 0 to 100.

2. Prefer the exact order-level calculation:

   100.0 * COUNT(
       CASE WHEN LOWER(order_status) = 'cancelled'
       THEN 1 END
   ) / NULLIF(COUNT(*), 0)

3. mart_daily_city_revenue.cancel_rate is a fraction.

4. When using that mart, calculate:

   100.0 * SUM(cancel_rate * orders)
   / NULLIF(SUM(orders), 0)

5. Never use AVG(cancel_rate) for aggregated rates.

6. Use cancellation_rate_pct as the output alias.

7. Never average daily AOV without weighting.
   Prefer order-level delivered sales amounts.

8. Revenue must exclude non-delivered orders.

9. For historical recent-period questions, anchor
   the period to the maximum available order_date
   unless the user explicitly specifies calendar dates.

10. Do not treat partial review enrichment as
    representative of the entire review population.

TEMPORAL ACCURACY:

- If no date range is requested, use the entire
  available historical dataset.

- Do not introduce arbitrary time filters.

- If the user requests the latest 30 days of
  available historical data, use MAX(order_date)
  as the inclusive end date and subtract 29 days
  for the inclusive start date.

- Distinguish the last calendar month from
  a rolling 30-day period.

- Include the actual date range in the result
  when a time filter is applied.
"""

        messages = [
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": question
            }
        ]

        if feedback:
            messages.append({
                "role": "user",
                "content": (
                    "Correct the previous SQL using "
                    "this validation feedback:\n"
                    + feedback
                )
            })

        response = get_gateway().create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0,
            max_completion_tokens=2000
        )

        content = response.choices[0].message.content

        if not content:
            raise ValueError("LLM returned empty SQL")

        return self.extract_sql(content)

    def execute(self, question):


        # DETERMINISTIC_FAST_PATH
        if isinstance(question, str):
            fast_result = metric_engine.execute(
                question
            )
            if fast_result.get("status") == "success":
                evidence = fast_result["evidence"][0]
                metric = fast_result["metric"]
                table = (
                    "api_dim_customer"
                    if metric == "total_customers"
                    else "api_reviews"
                    if metric == "total_reviews"
                    else "dim_restaurants"
                    if metric == "total_restaurants"
                    else "api_fct_orders"
                )
                return {
                    "status": "success",
                    "tool": "execute_sql",
                    "question": question,
                    "source": "duckdb",
                    "sql": evidence["sql"],
                    "tables": [table],
                    "columns": evidence["columns"],
                    "rows": evidence["rows"],
                    "row_count": evidence["row_count"],
                    "attempts": 0,
                    "query_seconds":
                        fast_result["total_seconds"],
                    "total_seconds":
                        fast_result["total_seconds"],
                    "execution_mode": "deterministic",
                    "llm_usage":
                        fast_result["llm_usage"],
                    "limitations":
                        fast_result["limitations"]
                }

        if not isinstance(question, str):
            raise ValueError("Question must be text")

        question = question.strip()

        if not question or len(question) > 2000:
            raise ValueError("Invalid question length")

        start = time.perf_counter()

        feedback = None
        attempts = []

        for attempt in range(1, self.max_attempts + 1):

            sql = None

            try:

                sql = self.generate_sql(
                    question,
                    feedback
                )

                validated = validator.validate(sql)

                query_start = time.perf_counter()

                rows = self.database.execute(
                    validated["sql"]
                )

                query_time = (
                    time.perf_counter() - query_start
                )

                return {
                    "status": "success",
                    "tool": self.name,
                    "question": question,
                    "source": "duckdb",
                    "sql": validated["sql"],
                    "tables": validated["tables"],
                    "columns": (
                        list(rows[0].keys())
                        if rows else []
                    ),
                    "rows": rows,
                    "row_count": len(rows),
                    "attempts": attempt,
                    "query_seconds": round(
                        query_time, 4
                    ),
                    "total_seconds": round(
                        time.perf_counter() - start, 4
                    ),
                    "limitations": [
                        "Historical analytical snapshot",
                        "Result limited to 100 rows",
                        "Generated SQL requires semantic verification"
                    ]
                }

            except SQLValidationError as error:

                feedback = (
                    f"Previous SQL: {sql}\n"
                    f"Validation error: {error}"
                )

            except Exception as error:

                error_type = type(error).__name__

                if error_type in {
                    "RateLimitError",
                    "GatewayUnavailable",
                    "AuthenticationError",
                    "APIConnectionError",
                    "APITimeoutError"
                }:

                    return {
                        "status": "error",
                        "tool": self.name,
                        "question": question,
                        "error": error_type,
                        "attempts": attempt,
                        "total_seconds": round(
                            time.perf_counter() - start,
                            4
                        )
                    }

                feedback = (
                    f"Previous SQL: {sql}\n"
                    f"Execution error: {error_type}"
                )

            attempts.append({
                "attempt": attempt,
                "status": "failed"
            })

        return {
            "status": "error",
            "tool": self.name,
            "question": question,
            "message": (
                "Unable to generate and execute "
                "a validated SQL query."
            ),
            "attempts": attempts,
            "total_seconds": round(
                time.perf_counter() - start, 4
            )
        }


sql_engine = DynamicSQLEngine()


if __name__ == "__main__":

    import sys

    question = (
        " ".join(sys.argv[1:])
        if len(sys.argv) > 1
        else "What are the top five cities by revenue?"
    )

    result = sql_engine.execute(question)

    print(json.dumps(
        result,
        indent=2,
        default=str
    ))
