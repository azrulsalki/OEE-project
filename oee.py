
#this ihis function to calculate OEE result

def calculate_oee(record):
    availability = record.operating_time / record.planned_time
    performance = record.total_units / (record.operating_time * 10)
    quality = record.good_units / record.total_units

    oee = availability * performance * quality

    return {
        "availability": round(availability, 4),
        "performance": round(performance, 4),
        "quality": round(quality, 4),
        "oee": round(oee, 4)
    }