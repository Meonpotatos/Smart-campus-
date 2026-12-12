"""Water leak detection, solar sizing and hourly weather forecast."""
import json
import urllib.request

LEAK_LITRES_PER_HOUR = 20   # flow above this in an empty washroom is suspicious
LEAK_HOURS = 3              # ...if it continues this many hours in a row
FORECAST_URL = ("https://api.open-meteo.com/v1/forecast?latitude=13.134&longitude=77.568"
                "&hourly=temperature_2m,relative_humidity_2m&forecast_days=1&timezone=Asia%2FKolkata")


def find_leak(litres, people):
    """litres and people are hour-by-hour lists. Returns the longest empty-but-flowing run."""
    best, run = [], []
    for hour, (flow, count) in enumerate(zip(litres, people)):
        if count == 0 and flow > LEAK_LITRES_PER_HOUR:
            run.append(hour)
            if len(run) > len(best):
                best = list(run)
        else:
            run = []
    return {"leak": len(best) >= LEAK_HOURS, "hours": best,
            "litres": round(sum(litres[h] for h in best))}


def solar_plan(passive_kwh_per_hour, sun_kwh_per_kwp, roof_m2):
    """Size panels to offset one day of always-on load. About 10 m2 of roof per kWp."""
    daily = passive_kwh_per_hour * 24
    kwp = daily / sun_kwh_per_kwp
    area = kwp * 10
    return {"daily_kwh": round(daily, 1), "kwp": round(kwp, 1), "area_m2": round(area),
            "coverage_pct": round(min(100, 100 * roof_m2 / area)) if area else 100}


def hourly_forecast():
    try:
        with urllib.request.urlopen(FORECAST_URL, timeout=4) as response:
            h = json.load(response)["hourly"]
        return h["temperature_2m"][:24], h["relative_humidity_2m"][:24], "live Open-Meteo"
    except Exception:
        return [26.0] * 24, [60.0] * 24, "offline fallback"
