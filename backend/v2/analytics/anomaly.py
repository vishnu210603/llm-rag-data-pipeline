import time
import numpy as np

from backend.v2.connectors.registry import registry


class AnomalyDetectionEngine:

    METRICS = {
        "revenue": {
            "expression": """
                SUM(
                    CASE WHEN is_delivered
                    THEN sales_amount ELSE 0 END
                )
            """,
            "unit": "INR",
            "adverse_direction": "low"
        },

        "orders": {
            "expression": "COUNT(*)",
            "unit": "orders",
            "adverse_direction": "low"
        },

        "cancellation_rate": {
            "expression": """
                100.0 * COUNT(*) FILTER (
                    WHERE LOWER(order_status) = 'cancelled'
                ) / NULLIF(COUNT(*), 0)
            """,
            "unit": "percent",
            "adverse_direction": "high"
        },

        "delivery_time": {
            "expression": """
                AVG(delivery_time_min) FILTER (
                    WHERE is_delivered
                )
            """,
            "unit": "minutes",
            "adverse_direction": "high"
        },

        "aov": {
            "expression": """
                AVG(sales_amount) FILTER (
                    WHERE is_delivered
                )
            """,
            "unit": "INR",
            "adverse_direction": "low"
        }
    }

    def __init__(self):

        self.db = registry.get("duckdb")

    def get_series(
        self,
        metric,
        city=None,
        days=180
    ):

        if metric not in self.METRICS:
            raise ValueError("Unsupported metric")

        days = max(30, min(int(days), 365))

        expression = self.METRICS[
            metric
        ]["expression"]

        city_filter = ""

        if city is not None:

            if not isinstance(city, str):
                raise ValueError("Invalid city")

            city = city.strip()

            if not city or len(city) > 100:
                raise ValueError("Invalid city")

            safe_city = city.replace("'", "''")

            city_filter = (
                f"AND LOWER(city) = LOWER('{safe_city}')"
            )

        sql = f"""
            WITH latest AS (
                SELECT MAX(order_date) AS max_date
                FROM api_fct_orders
                WHERE 1=1 {city_filter}
            )

            SELECT
                order_date,
                {expression} AS value,
                COUNT(*) AS order_count

            FROM api_fct_orders

            WHERE order_date >= (
                SELECT max_date
                    - INTERVAL '{days - 1} days'
                FROM latest
            )

            {city_filter}

            GROUP BY order_date
            ORDER BY order_date
        """

        rows = self.db.execute(sql)

        return [
            {
                "date": str(row["order_date"]),
                "value": float(row["value"]),
                "order_count": int(row["order_count"])
            }
            for row in rows
            if row["value"] is not None
        ]

    def execute(
        self,
        metric,
        city=None,
        days=180,
        window=28,
        threshold=3.5
    ):

        start = time.perf_counter()

        window = max(14, min(int(window), 90))

        threshold = float(threshold)

        if not np.isfinite(threshold):
            raise ValueError("Invalid threshold")

        if threshold < 2 or threshold > 10:
            raise ValueError("Invalid threshold")

        series = self.get_series(
            metric,
            city,
            days
        )

        if len(series) <= window:

            return {
                "status": "no_evidence",
                "reason": "Insufficient historical data",
                "observations": len(series)
            }

        values = np.array([
            row["value"]
            for row in series
        ], dtype=float)

        anomalies = []

        direction = self.METRICS[
            metric
        ]["adverse_direction"]

        for index in range(window, len(values)):

            history = values[
                index - window:index
            ]

            median = float(
                np.median(history)
            )

            mad = float(
                np.median(
                    np.abs(history - median)
                )
            )

            if mad > 1e-10:

                scale = 1.4826 * mad
                method = "rolling_mad"

            else:

                scale = float(
                    np.std(history, ddof=1)
                )

                method = "rolling_std"

            if scale <= 1e-10:
                continue

            current = float(values[index])

            score = (
                current - median
            ) / scale

            if abs(score) < threshold:
                continue

            adverse = (
                (direction == "high" and score > 0)
                or
                (direction == "low" and score < 0)
            )

            anomalies.append({
                "date": series[index]["date"],
                "observed_value": current,
                "baseline_value": median,
                "absolute_deviation": current - median,
                "deviation_pct": (
                    100 * (current - median) / abs(median)
                    if median != 0 else None
                ),
                "anomaly_score": float(score),
                "order_count": series[index]["order_count"],
                "direction": (
                    "high" if score > 0 else "low"
                ),
                "business_risk": (
                    "adverse" if adverse else "favourable"
                ),
                "method": method
            })

        anomalies.sort(
            key=lambda row: abs(
                row["anomaly_score"]
            ),
            reverse=True
        )

        return {
            "status": "success",
            "metric": metric,
            "unit": self.METRICS[metric]["unit"],
            "city": city or "All cities",
            "method": "Rolling robust anomaly detection",
            "window": window,
            "threshold": threshold,
            "observations": len(series),
            "evaluated_observations": len(series) - window,
            "date_range": {
                "start": series[0]["date"],
                "end": series[-1]["date"]
            },
            "anomaly_count": len(anomalies),
            "adverse_anomaly_count": sum(
                row["business_risk"] == "adverse"
                for row in anomalies
            ),
            "anomalies": anomalies[:20],
            "series": series,
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Historical dataset, not live monitoring.",
                "Anomalies indicate unusual observations, not causes.",
                "Rolling baseline does not explicitly model seasonality.",
                "Anomaly scores are not probabilities.",
                "Low-volume segments may produce unstable metrics."
            ]
        }


anomaly_engine = AnomalyDetectionEngine()