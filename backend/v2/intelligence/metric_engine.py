import re
import time
from datetime import datetime, timezone
from backend.v2.connectors.registry import registry
METRICS = {
    "total_orders": {
        "label": "Total historical orders",
        "unit": "orders",
        "sql": """
            SELECT COUNT(*) AS total_orders
            FROM api_fct_orders
        """
    },
    "revenue": {
        "label": "Total historical delivered revenue",
        "unit": "INR",
        "sql": """
            SELECT SUM(sales_amount) AS revenue
            FROM api_fct_orders
            WHERE is_delivered = TRUE
        """
    },
    "aov": {
        "label": "Historical average delivered order value",
        "unit": "INR",
        "sql": """
            SELECT AVG(sales_amount) AS aov
            FROM api_fct_orders
            WHERE is_delivered = TRUE
        """
    },
    "cancellation_rate_pct": {
        "label": "Historical cancellation rate",
        "unit": "%",
        "sql": """
            SELECT
                100.0 * COUNT(
                    CASE
                        WHEN LOWER(order_status) = 'cancelled'
                        THEN 1
                    END
                ) / NULLIF(COUNT(*), 0)
                AS cancellation_rate_pct
            FROM api_fct_orders
        """
    },
    "avg_delivery_minutes": {
        "label": "Historical average delivery time",
        "unit": "minutes",
        "sql": """
            SELECT AVG(delivery_time_min)
                AS avg_delivery_minutes
            FROM api_fct_orders
            WHERE is_delivered = TRUE
        """
    },
    "total_customers": {
        "label": "Total customers in demographic snapshot",
        "unit": "customers",
        "sql": """
            SELECT SUM(customer_count) AS total_customers
            FROM api_dim_customer
        """
    },
    "total_reviews": {
        "label": "Total historical review records",
        "unit": "reviews",
        "sql": """
            SELECT COUNT(*) AS total_reviews
            FROM api_reviews
        """
    },
    "total_restaurants": {
        "label": "Total restaurants in snapshot",
        "unit": "restaurants",
        "sql": """
            SELECT COUNT(*) AS total_restaurants
            FROM dim_restaurants
        """
    }
}
# Conservative, full-question matching.
# Unsupported filters and compound questions
# must fall back to the intelligence engine.
PATTERNS = {
    "total_orders": [
        r"(?:total )?(?:number of )?(?:historical )?orders",
        r"(?:total )?(?:historical )?number of orders",
        r"how many (?:historical )?orders (?:are there|were placed)"
    ],
    "revenue": [
        r"(?:total )?(?:historical )?(?:delivered )?revenue",
        r"(?:total )?(?:historical )?gmv"
    ],
    "aov": [
        r"(?:historical )?average (?:delivered )?order value",
        r"(?:historical )?average order value for delivered orders",
        r"(?:historical )?aov"
    ],
    "cancellation_rate_pct": [
        r"(?:overall )?(?:historical )?cancellation rate(?: percentage)?"
    ],
    "avg_delivery_minutes": [
        r"(?:historical )?average delivery time(?: in minutes)?(?: for delivered orders)?"
    ],
    "total_customers": [
        r"total (?:number of )?customers",
        r"how many customers are there"
    ],
    "total_reviews": [
        r"total (?:number of )?(?:historical )?reviews",
        r"how many reviews are there"
    ],
    "total_restaurants": [
        r"total (?:number of )?restaurants",
        r"how many restaurants are there"
    ]
}
class DeterministicMetricEngine:
    name = "deterministic_metric"
    def __init__(self):
        self.database = registry.get("duckdb")
    @staticmethod
    def normalize(question):
        text = question.lower().strip()
        text = re.sub(r"[?.!]+$", "", text)
        text = re.sub(r"\s+", " ", text)
        text = re.sub(
            r"^(?:please )?(?:what is|what are|show me|"
            r"tell me|calculate|give me|return) ",
            "",
            text
        )
        text = re.sub(r"^the ", "", text)
        return text.strip()
    def resolve(self, question):
        if not isinstance(question, str):
            return None
        if not question.strip() or len(question) > 2000:
            return None
        normalized = self.normalize(question)
        matches = []
        for metric, patterns in PATTERNS.items():
            for pattern in patterns:
                if re.fullmatch(pattern, normalized):
                    matches.append(metric)
                    break
        if len(matches) == 1:
            return matches[0]
        return None
    @staticmethod
    def format_value(value, unit):
        if value is None:
            return "Unavailable"
        if unit == "INR":
            return f"\u20b9{value:,.2f}"
        if unit == "%":
            return f"{value:.4f}%"
        if unit == "minutes":
            return f"{value:.2f} minutes"
        return f"{int(value):,}"
    def execute(self, question):
        start = time.perf_counter()
        metric = self.resolve(question)
        if metric is None:
            return {
                "status": "unsupported",
                "question": question,
                "reason": "No unambiguous deterministic match"
            }
        definition = METRICS[metric]
        sql = definition["sql"].strip()
        try:
            rows = self.database.execute(sql)
            if len(rows) != 1:
                raise RuntimeError("Expected one aggregate row")
            value = rows[0][metric]
            if value is None:
                raise RuntimeError("Metric is unavailable")
            formatted = self.format_value(
                value,
                definition["unit"]
            )
            evidence = {
                "status": "success",
                "source_id": "T1",
                "tool": "execute_sql",
                "source": "duckdb",
                "question": question,
                "sql": sql,
                "columns": [metric],
                "rows": rows,
                "row_count": 1,
                "execution_mode": "deterministic"
            }
            return {
                "status": "success",
                "question": question,
                "execution_mode": "deterministic",
                "metric": metric,
                "value": value,
                "unit": definition["unit"],
                "answer": (
                    f"{definition['label']} is "
                    f"**{formatted}** [T1]."
                ),
                "source": "duckdb",
                "tool_calls": 1,
                "planning_rounds": 0,
                "failed_tools": 0,
                "agent_error": None,
                "evidence": [evidence],
                "citation_validation": {
                    "citations_found": ["T1"],
                    "valid_source_ids": ["T1"],
                    "invalid_citations": [],
                    "passed": True
                },
                "llm_usage": {
                    "llm_requests": 0,
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0,
                    "rate_limit_errors": 0,
                    "retries": 0
                },
                "generated_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "total_seconds": round(
                    time.perf_counter() - start, 4
                ),
                "limitations": [
                    "Historical analytical snapshot",
                    "Not live Zomato transaction data",
                    "Predefined business metric"
                ]
            }
        except Exception as error:
            return {
                "status": "error",
                "question": question,
                "metric": metric,
                "execution_mode": "deterministic",
                "error": type(error).__name__,
                "total_seconds": round(
                    time.perf_counter() - start, 4
                )
            }
metric_engine = DeterministicMetricEngine()
