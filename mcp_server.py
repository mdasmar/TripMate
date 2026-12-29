import os

import requests
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

load_dotenv()
mcp = FastMCP("TripMate weather")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")


def weather_request(endpoint, city):
    if not OPENWEATHER_API_KEY:
        return {}
    try:
        response = requests.get(
            f"https://api.openweathermap.org/data/2.5/{endpoint}",
            params={"q": city, "appid": OPENWEATHER_API_KEY, "units": "metric"},
            timeout=10,
        )
        if response.status_code != 200:
            return {}
        data = response.json()
        return data if isinstance(data, dict) else {}
    except (requests.RequestException, ValueError):
        return {}


@mcp.tool()
def get_current_weather(city: str):
    """Return current conditions in metric units for a city."""
    data = weather_request("weather", city)
    try:
        return {
            "city": data["name"],
            "temperature_c": data["main"]["temp"],
            "feels_like_c": data["main"]["feels_like"],
            "humidity": data["main"]["humidity"],
            "condition": data["weather"][0]["description"],
            "wind_speed": data["wind"]["speed"],
            "observed_at": data.get("dt"),
        }
    except (KeyError, IndexError, TypeError):
        return {"error": "Current conditions unavailable"}


@mcp.tool()
def get_forecast(city: str):
    """Return up to five three-hour forecast slots, with UTC times."""
    data = weather_request("forecast", city)
    forecast = []
    entries = data.get("list")
    if isinstance(entries, list):
        for item in entries[:5]:
            try:
                forecast.append({
                    "datetime": item["dt_txt"],
                    "temperature": item["main"]["temp"],
                    "weather": item["weather"][0]["description"],
                })
            except (KeyError, IndexError, TypeError):
                continue
    return {"city": city, "forecast": forecast}


if __name__ == "__main__":
    mcp.run()
