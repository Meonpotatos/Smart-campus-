import random
import pandas as pd

ROOMS = {
    "Lab_A": {"type_id": 0, "base_kwh": 1.2, "max_cap": 60},
    "Lab_B": {"type_id": 0, "base_kwh": 1.0, "max_cap": 50},
    "Room_101": {"type_id": 1, "base_kwh": 0.4, "max_cap": 80},
    "Room_102": {"type_id": 1, "base_kwh": 0.4, "max_cap": 80},
    "Auditorium": {"type_id": 2, "base_kwh": 2.0, "max_cap": 250},
    "Server_Room": {"type_id": 3, "base_kwh": 5.5, "max_cap": 5},
}

rows = []
corpus_sentences = []

for _ in range(3000):
    room_name = random.choice(list(ROOMS.keys()))
    info = ROOMS[room_name]
    hour = random.randint(0, 23)

    if 8 <= hour <= 18:
        campus_occupancy = random.randint(400, 1800)
        scheduled_class = random.choice([0, 1, 1]) if room_name != "Server_Room" else 0
    else:
        campus_occupancy = random.randint(0, 80)
        scheduled_class = 0

    if scheduled_class == 1:
        class_occupancy = random.randint(10, info["max_cap"])
    else:
        class_occupancy = 0 if room_name != "Server_Room" else random.randint(0, 1)

    temp_c = round(random.uniform(18.0, 34.0), 1)
    humidity = random.randint(40, 85)

    # Physics-informed normal baseline electricity usage
    expected_kwh = info["base_kwh"]
    if scheduled_class == 1:
        expected_kwh += 2.5
    expected_kwh += class_occupancy * 0.05
    expected_kwh += (campus_occupancy / 1000.0) * 0.3
    if temp_c > 25.0:
        expected_kwh += (temp_c - 25.0) * 0.35

    expected_kwh = round(max(0.2, expected_kwh + random.uniform(-0.15, 0.15)), 2)

    rows.append({
        "room_name": room_name,
        "room_type_id": info["type_id"],
        "hour": hour,
        "scheduled_class": scheduled_class,
        "class_occupancy": class_occupancy,
        "campus_occupancy": campus_occupancy,
        "temp_c": temp_c,
        "humidity": humidity,
        "expected_kwh": expected_kwh
    })

    waste_sample = round(random.uniform(2.0, 9.5), 1)
    corpus_sentences.append(
        f"ALERT {room_name} | {room_name} IS CONSUMING {waste_sample} KWH ABOVE EXPECTED BASELINE "
        f"WITH ZERO SCHEDULED CLASSES AND ZERO ROOM OCCUPANCY RECOMMEND SHUTTING DOWN IDLE HVAC AND LIGHTING TO PREVENT AVOIDABLE WASTE"
    )

pd.DataFrame(rows).to_csv("campus_training.csv", index=False)
with open("alert_corpus.txt", "w") as f:
    f.write("\n".join(corpus_sentences))

print("DONE: Generated campus_training.csv and alert_corpus.txt")
