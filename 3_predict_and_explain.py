"""Master inference: live weather -> neural network -> savings -> safety -> explanation."""
import json
import random
import urllib.request
from pathlib import Path

import joblib
import numpy as np
import torch
import torch.nn as nn

from calculator import calculate_savings, clean_reading
from safety import DEMO_SCENARIOS, check_safety

HERE = Path(__file__).parent

# Same room ids as 1_generate_data.py
ROOM_TYPE_IDS = {"Lab_A": 0, "Lab_B": 0, "Room_101": 1, "Room_102": 1,
                 "Auditorium": 2, "Server_Room": 3}

# Ignore small differences: they are within the model's normal error
WASTE_THRESHOLD_KWH = 0.5

# Approximate location of BMSIT&M, Yelahanka
WEATHER_URL = ("https://api.open-meteo.com/v1/forecast?latitude=13.134&longitude=77.568"
               "&current=temperature_2m,relative_humidity_2m")


class EnergyPredictorNet(nn.Module):
    """Must match the network in 2_train_brain.py exactly."""
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(7, 32), nn.ReLU(),
                                 nn.Linear(32, 16), nn.ReLU(),
                                 nn.Linear(16, 1))

    def forward(self, x):
        return self.net(x)


model = EnergyPredictorNet()
model.load_state_dict(torch.load(HERE / "energy_model.pth", weights_only=True))
model.eval()
scaler = joblib.load(HERE / "feature_scaler.pkl")
with open(HERE / "campus_lm.json") as f:
    language_model = json.load(f)


def get_weather():
    try:
        with urllib.request.urlopen(WEATHER_URL, timeout=4) as response:
            now = json.load(response)["current"]
        return {"temp_c": float(now["temperature_2m"]),
                "humidity": float(now["relative_humidity_2m"]), "source": "live Open-Meteo"}
    except Exception:
        return {"temp_c": 26.0, "humidity": 60.0, "source": "offline fallback"}


def predict_expected_kwh(r):
    # Same feature order as FEATURES in 2_train_brain.py
    features = np.array([[ROOM_TYPE_IDS[r["room_name"]], r["hour"], r["scheduled_class"],
                          r["class_occupancy"], r["campus_occupancy"],
                          r["temp_c"], r["humidity"]]], dtype=float)
    scaled = torch.tensor(scaler.transform(features), dtype=torch.float32)
    with torch.no_grad():
        return round(max(0.0, model(scaled).item()), 2)


def write_alert(room_name, waste_kwh):
    """The local trigram model writes the words; the waste number comes from our calculation."""
    words = ["ALERT", room_name]
    for _ in range(60):
        choices = language_model.get(f"{words[-2]} {words[-1]}")
        if not choices:
            break
        words.append(random.choice(choices))

    # Replace whatever number the language model picked with the real one
    for i in range(1, len(words)):
        if words[i - 1] == "CONSUMING":
            words[i] = f"{waste_kwh:.2f}"

    text = " ".join(words).split("|", 1)[-1].strip()
    return text.replace(" WITH ", " with ").capitalize().replace(room_name.lower(), room_name).replace("kwh", "kWh") + "."


def analyse(reading, weather=None):
    r = clean_reading(reading)
    weather = weather or get_weather()
    r.update(temp_c=weather["temp_c"], humidity=weather["humidity"])
    allowed, reasons = check_safety(r)

    needed = ("scheduled_class", "class_occupancy", "campus_occupancy")
    expected = None
    if all(r[key] is not None for key in needed):
        expected = predict_expected_kwh(r)
    savings = calculate_savings(r["actual_kwh"], expected)

    if not allowed:
        status, message = "blocked", "No shutdown. " + "; ".join(reasons) + "."
    elif savings["waste_kwh"] is None:
        status, message = "blocked", "No shutdown. A meter or occupancy reading is missing."
    elif savings["waste_kwh"] < WASTE_THRESHOLD_KWH:
        status, message = "normal", "Usage is close to expected. Nothing to do."
    else:
        status, message = "recommend", write_alert(r["room_name"], savings["waste_kwh"])

    return {"status": status, "message": message, "expected_kwh": expected,
            "actual_kwh": r["actual_kwh"], "weather": weather, **savings}


def demo_reading(name):
    """A safety.py scenario plus the extra details the neural network needs."""
    server = name.startswith("5")
    room = dict(DEMO_SCENARIOS[name])
    room.update(room_name="Server_Room" if server else "Room_101",
                hour=23 if server else 11,
                campus_occupancy=20 if server else 900)
    return room


if __name__ == "__main__":
    weather = get_weather()
    print(f"Weather: {weather['temp_c']} C, {weather['humidity']}% ({weather['source']})\n")
    for name in DEMO_SCENARIOS:
        result = analyse(demo_reading(name), weather)
        print(name)
        print(f"  expected {result['expected_kwh']} kWh, actual {result['actual_kwh']} kWh")
        print(f"  {result['status'].upper()}: {result['message']}\n")
