"""Deterministic safety guardrails. These rules always override the AI models."""


def check_safety(room):
    """Return (allowed, reasons). allowed=True means a shutdown may be SUGGESTED."""
    reasons = []

    # Fail safe: if we don't know something, we don't shut anything down.
    for key in ("scheduled_class", "has_exam", "class_occupancy", "room_type"):
        value = room.get(key)
        if value is None or value != value or str(value).strip() == "":  # value != value catches NaN
            reasons.append(f"Missing data: {key}")
    if reasons:
        return False, reasons

    if room["scheduled_class"]:
        reasons.append("A class is scheduled")
    if room["has_exam"]:
        reasons.append("An exam is in progress")
    if room["class_occupancy"] > 0:
        reasons.append("People are in the room")
    if str(room["room_type"]).strip().lower().replace(" ", "_") == "server_room":
        reasons.append("Server rooms are never shut down")

    return len(reasons) == 0, reasons


def _room(scheduled, exam, people, room_type, actual):
    return {"scheduled_class": scheduled, "has_exam": exam, "class_occupancy": people,
            "room_type": room_type, "actual_kwh": actual}


# Five demo scenarios for the judges (actual_kwh values are made up for the demo)
DEMO_SCENARIOS = {
    "1. Empty classroom, power still on": _room(0, 0, 0, "Classroom", 6.5),
    "2. Class in session": _room(1, 0, 45, "Classroom", 7.0),
    "3. Exam in progress": _room(0, 1, 30, "Classroom", 5.5),
    "4. Students studying, no class": _room(0, 0, 8, "Classroom", 4.0),
    "5. Server room at night": _room(0, 0, 0, "Server_Room", 12.0),
}


if __name__ == "__main__":
    for name, room in DEMO_SCENARIOS.items():
        allowed, reasons = check_safety(room)
        print(name, "->", "CAN SUGGEST SHUTDOWN" if allowed else "BLOCKED: " + ", ".join(reasons))