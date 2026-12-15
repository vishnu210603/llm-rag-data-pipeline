import time
from datetime import date

from backend.v2.connectors.registry import registry
from backend.v2.analytics.anomaly import anomaly_engine


class AlertInvestigationEngine:

    def __init__(self):

        self.db = registry.get("duckdb")

    def execute(
        self,
        metric,
        event_date,
        city=None
    ):

        start = time.perf_counter()

        if metric not in anomaly_engine.METRICS:
            raise ValueError("Unsupported metric")

        event = date.fromisoformat(event_date)
        event_date = event.isoformat()

        city_filter = ""

        if city is not None:

            if (
                not isinstance(city, str)
                or not city.strip()
                or len(city) > 100
            ):
                raise ValueError("Invalid city")

            safe_city = city.strip().replace("'", "''")

            city_filter = (
                f"AND LOWER(city) = LOWER('{safe_city}')"
            )

        expression = anomaly_engine.METRICS[
            metric
        ]["expression"]

        daily_sql = f"""
            SELECT
                order_date,
                {expression} AS metric_value,
                COUNT(*) AS total_orders,
                COUNT(*) FILTER (
                    WHERE LOWER(order_status) = 'cancelled'
                ) AS cancelled_orders,
                COUNT(*) FILTER (
                    WHERE is_delivered
                ) AS delivered_orders,
                SUM(
                    CASE WHEN is_delivered
                    THEN sales_amount ELSE 0 END
                ) AS revenue,
                AVG(sales_amount) FILTER (
                    WHERE is_delivered
                ) AS aov,
                AVG(delivery_time_min) FILTER (
                    WHERE is_delivered
                ) AS avg_delivery_minutes

            FROM api_fct_orders

            WHERE order_date BETWEEN
                DATE '{event_date}' - INTERVAL '28 days'
                AND DATE '{event_date}'

            {city_filter}

            GROUP BY order_date
            ORDER BY order_date
        """

        daily_rows = self.db.execute(daily_sql)

        event_rows = [
            row for row in daily_rows
            if str(row["order_date"]) == event_date
        ]

        if not event_rows:

            return {
                "status": "no_evidence",
                "reason": "No orders for requested date and city"
            }

        event_metrics = event_rows[0]

        # Compare with previous occurrences of
        # the same weekday to reduce weekly bias.

        comparable_days = [
            row for row in daily_rows
            if str(row["order_date"]) != event_date
            and date.fromisoformat(
                str(row["order_date"])
            ).weekday() == event.weekday()
        ]

        if not comparable_days:

            return {
                "status": "no_evidence",
                "reason": "No comparable historical weekdays"
            }

        comparisons = []

        for key in [
            "metric_value",
            "total_orders",
            "cancelled_orders",
            "delivered_orders",
            "revenue",
            "aov",
            "avg_delivery_minutes"
        ]:

            values = [
                float(row[key])
                for row in comparable_days
                if row.get(key) is not None
            ]

            if not values or event_metrics.get(key) is None:
                continue

            baseline = sum(values) / len(values)

            observed = float(event_metrics[key])

            comparisons.append({
                "metric": key,
                "observed": observed,
                "same_weekday_baseline": baseline,
                "absolute_change": observed - baseline,
                "relative_change_pct": (
                    100 * (observed - baseline) / abs(baseline)
                    if baseline != 0 else None
                )
            })

        segments_sql = f"""
            SELECT
                cuisine,
                COUNT(*) AS total_orders,
                COUNT(*) FILTER (
                    WHERE LOWER(order_status) = 'cancelled'
                ) AS cancelled_orders,
                100.0 * COUNT(*) FILTER (
                    WHERE LOWER(order_status) = 'cancelled'
                ) / NULLIF(COUNT(*), 0)
                    AS cancellation_rate_pct,
                {expression} AS metric_value,
                SUM(
                    CASE WHEN is_delivered
                    THEN sales_amount ELSE 0 END
                ) AS revenue,
                AVG(sales_amount) FILTER (
                    WHERE is_delivered
                ) AS aov

            FROM api_fct_orders

            WHERE order_date = DATE '{event_date}'

            {city_filter}

            GROUP BY cuisine
            ORDER BY total_orders DESC, cuisine ASC
            LIMIT 10
        """

        segments = self.db.execute(segments_sql)

        return {
            "status": "success",
            "metric": metric,
            "unit": anomaly_engine.METRICS[metric]["unit"],
            "event_date": event_date,
            "city": city or "All cities",
            "event_metrics": event_metrics,
            "comparable_days": [
                str(row["order_date"])
                for row in comparable_days
            ],
            "comparison": comparisons,
            "segments": segments,
            "segment_selection": "Top 10 cuisines by order volume",
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Historical event investigation.",
                "Baseline uses up to four previous matching weekdays.",
                "Segment results describe event-day performance.",
                "Segment-level historical baselines are not calculated.",
                "Associations do not establish root causes.",
                "Cancellation reasons and operational event logs are unavailable."
            ]
        }


alert_investigation_engine = AlertInvestigationEngine()