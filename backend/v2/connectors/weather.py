from datetime import datetime, timezone
from functools import lru_cache
import httpx
GEOCODING_URL = (
    "https://geocoding-api.open-meteo.com/v1/search"
)
WEATHER_URL = (
    "https://api.open-meteo.com/v1/forecast"
)
class WeatherConnector:
    name = "open_meteo"
    @staticmethod
    @lru_cache(maxsize=128)
    def geocode(city):
        aliases = {
            "bangalore": "Bengaluru",
            "bombay": "Mumbai",
            "calcutta": "Kolkata",
            "madras": "Chennai"
        }
        search_name = aliases.get(
            city.lower().strip(),
            city.strip()
        )
        response = httpx.get(
            GEOCODING_URL,
            params={
                "name": search_name,
                "count": 10,
                "language": "en",
                "format": "json",
                "countryCode": "IN"
            },
            timeout=15
        )
        response.raise_for_status()
        results = response.json().get(
            "results", []
        )
        indian_results = [
            item for item in results
            if item.get("country_code") == "IN"
        ]
        if not indian_results:
            raise ValueError(
                f"Indian city not found: {city}"
            )
        location = indian_results[0]
        return {
            "city": location["name"],
            "latitude": location["latitude"],
            "longitude": location["longitude"],
            "state": location.get("admin1"),
            "country": location.get("country")
        }
    def get_weather(self, city):
        location = self.geocode(city)
        response = httpx.get(
            WEATHER_URL,
            params={
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "current": (
                "temperature_2m,"
                "relative_humidity_2m,"
                "apparent_temperature,"
                "precipitation,"
                "rain,"
                "weather_code,"
                "wind_speed_10m,"
                "is_day"
                ),
                "daily": (
            "temperature_2m_max,"
            "temperature_2m_min,"
            "precipitation_sum,"
            "precipitation_probability_max,"
            "weather_code,"
            "sunrise,"
            "sunset,"
            "wind_speed_10m_max"
                ),
                "timezone": "Asia/Kolkata",
                "forecast_days": 3
            },
            timeout=20
        )
        response.raise_for_status()
        data = response.json()
        return {
            "source": self.name,
            "location": location,
            "timezone": data.get("timezone"),
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "current": data.get("current", {}),
            "current_units": data.get(
                "current_units", {}
            ),
            "forecast": data.get("daily", {}),
            "forecast_units": data.get(
                "daily_units", {}
            ),
            "status": "success",
        }
    def health_check(self):
        try:
            result = self.get_weather("Bangalore")
            return {
                "source": self.name,
                "status": "connected",
                "location": result["location"]
            }
        except Exception as error:
            return {
                "source": self.name,
                "status": "error",
                "message": str(error)
            }
if __name__ == "__main__":
    import json
    connector = WeatherConnector()
    print(
        json.dumps(
            connector.get_weather("Bangalore"),
            indent=2
        )
    )
