from collections import defaultdict

def calculate_oee_metrics(records):
    if not records:
        return {}

    planned = sum(r["planned_time"] for r in records)
    operating = sum(r["operating_time"] for r in records)
    total = sum(r["total_units"] for r in records)
    good = sum(r["good_units"] for r in records)

    availability = operating / planned if planned else 0
    performance = total / (operating * 10) if operating else 0
    quality = good / total if total else 0

    return {
        "availability": round(availability, 4),
        "performance": round(performance, 4),
        "quality": round(quality, 4),
        "oee": round(availability * performance * quality, 4)
    }


def group_by_machine(records):
    grouped = defaultdict(list)
    for r in records:
        grouped[r["machine_id"]].append(r)
    return grouped


def get_shift(hour):
    if 6 <= hour < 14:
        return "morning"
    elif 14 <= hour < 22:
        return "afternoon"
    return "night"