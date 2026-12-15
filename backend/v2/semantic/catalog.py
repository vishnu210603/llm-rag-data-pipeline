import json
import time
from datetime import datetime, timezone
from threading import RLock
from backend.v2.connectors.registry import registry
TABLE_METADATA = {
    "api_fct_orders": {
        "description": (
            "Historical order-level transactions "
            "including revenue, delivery and cancellation."
        ),
        "grain": "One row per order",
        "category": "transactions"
    },
    "api_dim_customer": {
        "description": (
            "Aggregated customer demographics "
            "by age, gender and income."
        ),
        "grain": "One row per demographic group",
        "category": "customers"
    },
    "dim_restaurants": {
        "description": (
            "Restaurant attributes, cuisines, "
            "locations and ratings."
        ),
        "grain": "One row per restaurant",
        "category": "restaurants"
    },
    "api_reviews": {
        "description": (
            "Historical customer review text "
            "and associated ratings."
        ),
        "grain": "One row per review",
        "category": "reviews"
    },
    "api_review_enriched": {
        "description": (
            "Partial AI enrichment of customer reviews."
        ),
        "grain": "Enriched review record",
        "category": "reviews"
    },
    "mart_daily_city_revenue": {
        "description": (
            "Daily city-level revenue and order metrics."
        ),
        "grain": "City and order date",
        "category": "revenue"
    },
    "mart_delivery_sla": {
        "description": (
            "Delivery performance by city and order hour."
        ),
        "grain": "City and order hour",
        "category": "operations"
    },
    "mart_restaurant_performace": {
        "description": (
            "Restaurant-level revenue, ratings "
            "and delivery performance."
        ),
        "grain": "One row per restaurant",
        "category": "restaurants"
    }
}
BUSINESS_METRICS = {
    "total_orders": {
        "definition": "Count of all order records",
        "expression": "COUNT(*)",
        "table": "api_fct_orders"
    },
    "gmv": {
        "definition": "Sales amount of delivered orders",
        "expression": (
            "SUM(CASE WHEN is_delivered = TRUE "
            "THEN sales_amount ELSE 0 END)"
        ),
        "table": "api_fct_orders",
        "unit": "INR"
    },
    "aov": {
        "definition": (
            "Average sales amount per delivered order"
        ),
        "expression": (
            "AVG(CASE WHEN is_delivered = TRUE "
            "THEN sales_amount END)"
        ),
        "table": "api_fct_orders",
        "unit": "INR"
    },
    "cancellation_rate": {
        "definition": (
            "Cancelled orders divided by all orders "
            "multiplied by 100"
        ),
        "expression": (
            "100.0 * COUNT(CASE WHEN "
            "LOWER(order_status) = 'cancelled' "
            "THEN 1 END) / NULLIF(COUNT(*), 0)"
        ),
        "table": "api_fct_orders",
        "unit": "percent"
    },
    "avg_delivery_minutes": {
        "definition": (
            "Average delivery time of delivered orders"
        ),
        "expression": (
            "AVG(CASE WHEN is_delivered = TRUE "
            "THEN delivery_time_min END)"
        ),
        "table": "api_fct_orders",
        "unit": "minutes"
    },
    "total_customers": {
        "definition": (
            "Sum of customer counts in demographic groups"
        ),
        "expression": "SUM(customer_count)",
        "table": "api_dim_customer"
    }
}
RELATIONSHIPS = [
    {
        "left_table": "api_fct_orders",
        "right_table": "dim_restaurants",
        "left_key": "restaurant_id",
        "right_key": "restaurant_id",
        "relationship": "many_to_one"
    },
    {
        "left_table": "api_reviews",
        "right_table": "api_review_enriched",
        "left_key": "review_id",
        "right_key": "review_id",
        "relationship": "optional_enrichment",
        "recommended_join": "LEFT JOIN"
    }
]
class SemanticCatalog:
    def __init__(self, ttl=300):
        self.database = registry.get("duckdb")
        self.ttl = ttl
        self._cache = None
        self._cached_at = 0
        self._lock = RLock()
    def discover(self, force=False):
        with self._lock:
            if (
                not force
                and self._cache is not None
                and time.monotonic() - self._cached_at
                    < self.ttl
            ):
                return self._cache
            rows = self.database.execute("""
                SELECT
                    table_schema,
                    table_name,
                    column_name,
                    data_type,
                    is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'main'
                ORDER BY table_name, ordinal_position
            """)
            tables = {}
            for row in rows:
                name = row["table_name"].lower()
                if name not in tables:
                    tables[name] = {
                        "schema": row["table_schema"],
                        "table": name,
                        "metadata": TABLE_METADATA.get(
                            name, {
                                "description": (
                                    "Newly discovered table"
                                ),
                                "category": "unknown"
                            }
                        ),
                        "columns": []
                    }
                tables[name]["columns"].append({
                    "name": row["column_name"],
                    "type": row["data_type"],
                    "nullable": row["is_nullable"]
                })
            self._cache = {
                "source": "duckdb",
                "discovered_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "table_count": len(tables),
                "column_count": len(rows),
                "tables": tables,
                "metrics": BUSINESS_METRICS,
                "relationships": RELATIONSHIPS
            }
            self._cached_at = time.monotonic()
            return self._cache
    def get_table(self, name):
        catalog = self.discover()
        return catalog["tables"].get(name.lower())
    def get_metric(self, name):
        return BUSINESS_METRICS.get(name.lower())
    def get_llm_context(self):
        catalog = self.discover()
        lines = [
            "DATABASE DIALECT: DuckDB",
            "DATA SOURCE: Historical analytical snapshot",
            "",
            "AVAILABLE TABLES:"
        ]
        for name, table in catalog["tables"].items():
            columns = ", ".join(
                f"{column['name']} {column['type']}"
                for column in table["columns"]
            )
            lines.append(
                f"{name} ({columns})"
            )
            lines.append(
                table["metadata"]["description"]
            )
        lines.append("")
        lines.append("BUSINESS METRIC DEFINITIONS:")
        for name, metric in BUSINESS_METRICS.items():
            lines.append(
                f"{name}: {metric['definition']}; "
                f"SQL: {metric['expression']}; "
                f"Table: {metric['table']}"
            )
        lines.append("")
        lines.append("DECLARED RELATIONSHIPS:")
        for relationship in RELATIONSHIPS:
            lines.append(
                json.dumps(relationship)
            )
        lines.extend([
            "",
            "CONSTRAINTS:",
            "Use only approved analytical tables.",
            "Do not invent columns or metrics.",
            "Customer demographics are aggregated.",
            "Review enrichment covers only a subset.",
            "Historical data is not live order data.",
            "Prefer aggregate analytical queries.",
            "Use read-only SQL."
        ])
        return "\n".join(lines)
catalog = SemanticCatalog()
if __name__ == "__main__":
    result = catalog.discover()
    print("SEMANTIC CATALOG")
    print(f"Tables: {result['table_count']}")
    print(f"Columns: {result['column_count']}")
    print(f"Metrics: {len(result['metrics'])}")
    print(
        f"Relationships: "
        f"{len(result['relationships'])}"
    )
    print("\n" + "=" * 60)
    print(catalog.get_llm_context())
