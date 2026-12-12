"""Cleans raw readings and calculates savings."""
import math

RUPEES_PER_KWH = 8.0
CO2_KG_PER_KWH = 0.82


def to_number(value):
    """Return a number >= 0, or None if the value is missing or nonsense."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number) or number < 0:
        return None
    return number


def to_flag(value):
    """Return 1, 0, or None (unknown)."""
    text = str(value).strip().lower()
    if text in ("1", "1.0", "true", "yes"):
        return 1
    if text in ("0", "0.0", "false", "no"):
        return 0
    return None


def clean_reading(raw):
    """Missing values stay None. We never guess that a room is empty."""
    clean = dict(raw)
    for key in ("scheduled_class", "has_exam"):
        clean[key] = to_flag(raw.get(key))
    for key in ("class_occupancy", "campus_occupancy", "actual_kwh"):
        clean[key] = to_number(raw.get(key))
    return clean


def calculate_savings(actual_kwh, expected_kwh):
    """Waste = Actual - Expected (never below zero)."""
    actual, expected = to_number(actual_kwh), to_number(expected_kwh)
    if actual is None or expected is None:
        return {"waste_kwh": None, "rupees": None, "co2_kg": None}
    waste = max(0.0, actual - expected)
    return {"waste_kwh": round(waste, 2),
            "rupees": round(waste * RUPEES_PER_KWH, 2),
            "co2_kg": round(waste * CO2_KG_PER_KWH, 2)}


if __name__ == "__main__":
    print(calculate_savings(6.5, 1.5))  # expect 5.0 kWh, Rs 40, 4.1 kg CO2
    print(clean_reading({"scheduled_class": "no", "has_exam": 0, "class_occupancy": "",
                         "campus_occupancy": 200, "actual_kwh": "6.5"}))