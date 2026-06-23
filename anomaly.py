#function to trigger alert

def detect_anomaly(oee):
    alerts = []

    if oee["oee"] < 0.6:
        alerts.append("LOW_OEE")

    if oee["performance"] < 0.7:
        alerts.append("SLOW_MACHINE")

    if oee["quality"] < 0.85:
        alerts.append("HIGH_DEFECT_RATE")

    return alerts