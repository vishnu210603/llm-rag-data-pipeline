import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from backend.v2.connectors.registry import registry
from backend.v2.connectors.weather import WeatherConnector
class BusinessWeatherTool:
    name = "business_weather"
    def __init__(self):
        self.database = registry.get("duckdb")
        self.weather = WeatherConnector()
    def get_business_metrics(self, limit=5):
        limit = max(1, min(int(limit), 10))
        query = f"""
            SELECT
                city,
                COUNT(*) AS total_orders,
                SUM(
                    CASE
                        WHEN is_delivered = TRUE
                        THEN sales_amount
                        ELSE 0
                    END
                ) AS revenue,
                ROUND(
                    AVG(
                        CASE
                            WHEN is_delivered = TRUE
                            THEN delivery_time_min
                        END
                    ), 2
                ) AS avg_delivery_minutes,
                ROUND(
                    100.0 * COUNT(
                        CASE
                            WHEN LOWER(order_status)
                                = 'cancelled'
                            THEN 1
                        END
                    ) / COUNT(*), 2
                ) AS cancellation_rate
            FROM api_fct_orders
            WHERE city IS NOT NULL
            GROUP BY city
            ORDER BY revenue DESC
            LIMIT {limit}
        """
        return self.database.execute(query)
    def evaluate_weather(self, weather):
        forecast = weather.get("forecast", {})
        probabilities = forecast.get(
            "precipitation_probability_max", []
        )
        rainfall = forecast.get(
            "precipitation_sum", []
        )
        probability = (
            probabilities[0]
            if probabilities else None
        )
        rain_mm = (
            rainfall[0]
            if rainfall else None
        )
        if probability is None or rain_mm is None:
            level = "UNKNOWN"
        elif probability >= 70 and rain_mm >= 10:
            level = "HIGH"
        elif probability >= 40 or rain_mm >= 5:
            level = "MODERATE"
        else:
            level = "LOW"
        return {
            "weather_alert": level,
            "rain_probability": probability,
            "forecast_rainfall_mm": rain_mm,
            "forecast_date": (
                forecast.get("time") or [None]
            )[0]
        }
    def recommend(self, alert):
        recommendations = {
            "HIGH": (
                "Review rider availability, delivery "
                "capacity and potential SLA buffers."
            ),
            "MODERATE": (
                "Monitor weather updates and prepare "
                "contingency capacity if required."
            ),
            "LOW": (
                "No additional rain-related action "
                "indicated by the current forecast."
            ),
            "UNKNOWN": (
                "Weather evidence unavailable. "
                "Avoid weather-based decisions."
            )
        }
        return recommendations[alert]
    def analyze_city(self, business):
        city = business["city"]
        try:
            weather = self.weather.get_weather(city)
            assessment = self.evaluate_weather(
                weather
            )
            return {
                "city": city,
                "business_metrics": business,
                "weather_status": "available",
                "current_weather": weather["current"],
                "resolved_location": weather["location"],
                "weather_retrieved_at": (
                    weather["retrieved_at"]
                ),
                "assessment": assessment,
                "recommendation": self.recommend(
                    assessment["weather_alert"]
                )
            }
        except Exception as error:
            return {
                "city": city,
                "business_metrics": business,
                "weather_status": "unavailable",
                "error_type": type(error).__name__,
                "assessment": {
                    "weather_alert": "UNKNOWN"
                },
                "recommendation": self.recommend(
                    "UNKNOWN"
                )
            }
    def execute(self, limit=5):
        start = time.perf_counter()
        cities = self.get_business_metrics(limit)
        with ThreadPoolExecutor(
            max_workers=3
        ) as executor:
            results = list(
                executor.map(
                    self.analyze_city,
                    cities
                )
            )
        priority = {
            "HIGH": 3,
            "MODERATE": 2,
            "LOW": 1,
            "UNKNOWN": 0
        }
        results.sort(
            key=lambda item: (
                priority[
                    item["assessment"]["weather_alert"]
                ],
                item["business_metrics"]["revenue"]
            ),
            reverse=True
        )
        summary = {
            level: sum(
                item["assessment"]["weather_alert"]
                == level
                for item in results
            )
            for level in priority
        }
        return {
            "tool": self.name,
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "sources": [
                {
                    "name": "duckdb",
                    "type": "historical_business_data",
                    "table": "api_fct_orders"
                },
                {
                    "name": "open_meteo",
                    "type": "live_weather_forecast"
                }
            ],
            "cities_analyzed": len(results),
            "alert_summary": summary,
            "results": results,
            "execution_seconds": round(
                time.perf_counter() - start, 3
            ),
            "limitations": [
                "Business metrics are historical.",
                "Weather forecasts are time-sensitive.",
                "Alert thresholds are heuristic.",
                "Alerts do not predict delivery delays.",
                "No causal relationship has been validated."
            ],
            "status": (
                "no_evidence" if not results
                else "success" if all(
                    item["weather_status"] == "available"
                    for item in results
                )
                else "partial" if any(
                    item["weather_status"] == "available"
                    for item in results
                )
                else "error"
                ),
        }
if __name__ == "__main__":
    tool = BusinessWeatherTool()
    result = tool.execute(limit=5)
    print(
        json.dumps(
            result,
            indent=2,
            default=str
        )
    )
