import requests
import random
import time
from datetime import datetime, timezone

API_URL = "http://localhost:8000/records"

MACHINES = ["M1", "M2", "M3"]


def clamp(value, min_val, max_val):
    return max(min_val, min(value, max_val))

def generate_record():
    machine = random.choice(MACHINES)

    planned_time = 480

    # =========================
    # MACHINE BASELINE PROFILE
    # (industry-style stable behavior)
    # =========================
    if machine == "M1":
        base_speed = 10.5
        base_defect = 0.05
        efficiency = 0.88

    elif machine == "M2":
        base_speed = 9.0
        base_defect = 0.035
        efficiency = 0.92

    else:  # M3 (more stable but slower)
        base_speed = 8.0
        base_defect = 0.02
        efficiency = 0.95

    # =========================
    # DAILY VARIATION (smooth noise)
    # =========================
    speed_variation = random.gauss(0, 0.6)  # normal distribution
    defect_variation = random.gauss(0, 0.01)

    speed = clamp(base_speed + speed_variation, 6, 13)
    defect_rate = clamp(base_defect + defect_variation, 0.005, 0.12)

    # =========================
    # OPERATING TIME (efficiency-based)
    # =========================
    operating_time = planned_time * efficiency

    # small fluctuation like real machines
    operating_time += random.gauss(0, 25)
    operating_time = int(clamp(operating_time, 180, 480))

    # =========================
    # DOWNTIME EVENT (rare but impactful)
    # =========================
    if random.random() < 0.08:  # 8% chance breakdown
        downtime_factor = random.uniform(0.4, 0.75)
        operating_time = int(operating_time * downtime_factor)

        # breakdown increases defect rate slightly
        defect_rate *= random.uniform(1.2, 1.8)

    # =========================
    # PRODUCTION OUTPUT
    # =========================
    total_units = int(operating_time * speed)

    # defect is correlated to instability (not purely random)
    defective_units = int(total_units * defect_rate)

    # safety clamp (avoid nonsense data)
    defective_units = min(defective_units, total_units)
    good_units = total_units - defective_units

    return {
        "machine_id": machine,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "planned_time": planned_time,
        "operating_time": operating_time,
        "total_units": total_units,
        "good_units": good_units,
        "defective_units": defective_units
    }

def run_simulator ():
    while True:
        data = generate_record()
        response = requests.post(API_URL, json=data)

        print(
            f"{data['machine_id']} | "
            f"Status: {response.status_code} | "
            f"OEE Data Sent"
        )

        time.sleep(random.uniform(1, 3))  # real factory timing

    else:
        return("data stop sending")

if __name__ == "__main__":
    run_simulator ()


#debug check output data type to match database
# data = generate_record()
# response = requests.post(API_URL, json=data)

# print("\n--- RESPONSE DEBUG ---")
# print("Status:", response.status_code)
# print("Text:", response.text)
# print("----------------------\n")
