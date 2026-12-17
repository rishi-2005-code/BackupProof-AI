import httpx

CITIES = {
    "lucknow": {
        "name": "Lucknow",
        "latitude": 26.8467,
        "longitude": 80.9462,
        "scenario": "Cold and fog preparedness"
    },
    "delhi": {
        "name": "Delhi",
        "latitude": 28.6139,
        "longitude": 77.2090,
        "scenario": "Winter air pollution"
    },
    "shimla": {
        "name": "Shimla",
        "latitude": 31.1048,
        "longitude": 77.1734,
        "scenario": "Mountain winter preparedness"
    },
    "mumbai": {
        "name": "Mumbai",
        "latitude": 19.0760,
        "longitude": 72.8777,
        "scenario": "Festive season preparedness"
    }
}


def get_current(url, params):
    try:
        response = httpx.get(
            url, params=params, timeout=8.0
        )
        response.raise_for_status()
        current = response.json().get("current")
        return current if isinstance(current, dict) and current else None
    except (httpx.HTTPError, ValueError, AttributeError):
        return None


def get_winter_conditions(city="lucknow"):
    location = CITIES[city]

    params = {
        "latitude": location["latitude"],
        "longitude": location["longitude"],
        "timezone": "Asia/Kolkata"
    }

    weather = get_current(
        "https://api.open-meteo.com/v1/forecast",
        {
            **params,
            "current": (
                "temperature_2m,"
                "apparent_temperature,"
                "relative_humidity_2m,"
                "visibility,"
                "weather_code"
            )
        }
    )

    air = get_current(
        "https://air-quality-api.open-meteo.com/v1/air-quality",
        {
            **params,
            "current": "us_aqi,pm2_5,pm10"
        }
    )

    status = (
        "available" if weather and air
        else "partial" if weather or air
        else "offline"
    )

    return {
        "city": location["name"],
        "scenario": location["scenario"],
        "status": status,
        "weather": weather,
        "air_quality": air,
        "source": "Open-Meteo and CAMS",
        "aqi_standard": "US AQI",
        "data_type": "Model-based environmental estimates",
        "timezone": "Asia/Kolkata",
        "limitation": (
            "Environmental context only. Not an official "
            "weather warning or hospital demand prediction."
        )
    }
