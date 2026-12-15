import time
import httpx

from datetime import date, timedelta, datetime, timezone

from backend.v2.connectors.weather import WeatherConnector


class HistoricalWeatherConnector:

    API_URL = "https://archive-api.open-meteo.com/v1/archive"

    def __init__(self):

        self.weather = WeatherConnector()


    # SAFE_WEATHER_EXECUTION
    def execute(self, city, event_date, comparison_days=7):
        try:
            return self._execute_unchecked(
                city,
                event_date,
                comparison_days
            )
        except httpx.RequestError as exc:
            return {
                "status": "error",
                "source": "Open-Meteo",
                "error_type": type(exc).__name__,
                "reason": "External weather service unreachable",
                "retryable": True
            }
        except httpx.HTTPStatusError as exc:
            return {
                "status": "error",
                "source": "Open-Meteo",
                "http_status": exc.response.status_code,
                "reason": "External weather service returned an error"
            }
    def _execute_unchecked(
        self,
        city,
        event_date,
        comparison_days=7
    ):

        start = time.perf_counter()

        event = date.fromisoformat(event_date)

        if event >= date.today():

            raise ValueError(
                "Historical weather requires a past date"
            )

        if type(comparison_days) is not int:

            raise ValueError(
                "comparison_days must be an integer"
            )

        if not 1 <= comparison_days <= 30:

            raise ValueError(
                "comparison_days must be between 1 and 30"
            )

        location = self.weather.geocode(city)

        start_date = (
            event - timedelta(days=comparison_days)
        )

        params = {
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "start_date": start_date.isoformat(),
            "end_date": event.isoformat(),
            "timezone": "Asia/Kolkata",
            "daily": ",".join([
                "temperature_2m_max",
                "temperature_2m_min",
                "precipitation_sum",
                "rain_sum",
                "wind_speed_10m_max"
            ])
        }

        response = httpx.get(
            self.API_URL,
            params=params,
            timeout=30
        )

        response.raise_for_status()

        payload = response.json()

        daily = payload.get("daily", {})

        dates = daily.get("time", [])

        fields = [
            "temperature_2m_max",
            "temperature_2m_min",
            "precipitation_sum",
            "rain_sum",
            "wind_speed_10m_max"
        ]

        rows = []

        for index, day in enumerate(dates):

            row = {"date": day}

            for field in fields:

                values = daily.get(field, [])

                row[field] = (
                    values[index]
                    if index < len(values)
                    else None
                )

            rows.append(row)

        event_rows = [
            row for row in rows
            if row["date"] == event.isoformat()
        ]

        if not event_rows:

            return {
                "status": "no_evidence",
                "reason": "Historical weather unavailable"
            }

        observed = event_rows[0]

        previous = [
            row for row in rows
            if row["date"] < event.isoformat()
        ]

        comparisons = []

        for field in fields:

            values = [
                float(row[field])
                for row in previous
                if row.get(field) is not None
            ]

            if not values or observed.get(field) is None:
                continue

            baseline = sum(values) / len(values)

            current = float(observed[field])

            comparisons.append({
                "metric": field,
                "observed": current,
                "previous_days_average": baseline,
                "absolute_change": current - baseline,
                "baseline_observations": len(values)
            })

        return {
            "status": (
                "success" if comparisons else "partial"
            ),
            "source": "Open-Meteo Historical Weather API",
            "location": location,
            "event_date": event.isoformat(),
            "event_weather": observed,
            "comparison_days": comparison_days,
            "comparison": comparisons,
            "historical_weather": rows,
            "units": payload.get("daily_units", {}),
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_seconds": round(
                time.perf_counter() - start,
                4
            ),
            "limitations": [
                "Historical weather estimates may use reanalysis data.",
                "City-level weather does not represent every delivery location.",
                "Weather association does not establish cancellation causation.",
                "The business dataset may contain synthetic records."
            ]
        }


historical_weather = HistoricalWeatherConnector()