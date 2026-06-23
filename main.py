from fastapi import FastAPI, WebSocket, HTTPException
from datetime import datetime
from collections import defaultdict
import asyncio
from models import ProductionRecord , User , LoginRequest
from db import MongoDB
from oee import calculate_oee
from analytics import calculate_oee_metrics, group_by_machine, get_shift
from anomaly import detect_anomaly
from websocket_manager import ConnectionManager
from bson import ObjectId
from typing import Dict, Any
from auth import hash_password , verify_password

app = FastAPI()
db = MongoDB()
manager = ConnectionManager()


# =========================
# CREATE RECORD
# =========================
@app.post("/records")
async def create_record(record: ProductionRecord):

    data = record.model_dump()
    record_id = db.insert("production_records", data)

    oee_result = calculate_oee(record)
    alerts = detect_anomaly(oee_result)

    if manager.active_connections:
        await manager.broadcast({
            "machine_id": record.machine_id,
            "oee": oee_result["oee"],
            "alerts": alerts
        })

    return {
        "id": record_id,
        "oee": oee_result,
        "alerts": alerts
    }
# =========================
# DELETE RECORD
#==========================

@app.delete("/records/{record_id}")
def delete_record(record_id: str):

    result = db.collection.delete_one({"_id": ObjectId(record_id)})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")

    return {"message": "Record deleted successfully"}

# =========================
# SINGLE RECORD
# =========================
@app.get("/records/{record_id}")
def get_record(record_id: str):

    record = db.find_by_id("production_records", record_id)

    if not record:
        return {"error": "not found"}

    record["_id"] = str(record["_id"])
    return record


# =========================
# KPI SUMMARY
# =========================
@app.get("/analytics/kpi")
def get_kpi():

    records = db.find("production_records", {})

    if not records:
        return {
            "oee": 0,
            "availability": 0,
            "performance": 0,
            "quality": 0
        }

    latest = max(records, key=lambda x: x["timestamp"])

    ar = latest["operating_time"] / latest["planned_time"] if latest["planned_time"] else 0
    pr = latest["total_units"] / (latest["operating_time"] * 10) if latest["operating_time"] else 0
    qr = latest["good_units"] / latest["total_units"] if latest["total_units"] else 0

    oee = ar * pr * qr

    return {
        "oee": oee,
        "availability": ar,
        "performance": pr,
        "quality": qr,
        "timestamp": latest["timestamp"],
        "machine_id": latest["machine_id"]
    }


# =========================
# KPI HISTORY
# =========================
@app.get("/analytics/kpi-history")
def kpi_history(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    history = []

    for r in records:
        ar = r["operating_time"] / r["planned_time"] if r["planned_time"] else 0
        pr = r["total_units"] / (r["operating_time"] * 10) if r["operating_time"] else 0
        qr = r["good_units"] / r["total_units"] if r["total_units"] else 0

        history.append({
            "timestamp": r["timestamp"],
            "AR": ar,
            "PR": pr,
            "QR": qr
        })

    return history


@app.get("/analytics/kpi-latest")
def get_latest_kpi():

    records = db.find("production_records", {})

    if not records:
        return {}

    latest = max(records, key=lambda x: x["timestamp"])

    ar = latest["operating_time"] / latest["planned_time"] if latest["planned_time"] else 0
    pr = latest["total_units"] / (latest["operating_time"] * 10) if latest["operating_time"] else 0
    qr = latest["good_units"] / latest["total_units"] if latest["total_units"] else 0

    oee = ar * pr * qr

    return {
        "availability": ar,
        "performance": pr,
        "quality": qr,
        "oee": oee,
        "machine_id": latest["machine_id"],
        "timestamp": latest["timestamp"]
    }


# =========================
# HISTORIAN
# =========================
@app.get("/analytics/historian")
def get_historian(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    for r in records:
        r["_id"] = str(r["_id"])

    return records


# =========================
# PLANT OEE
# =========================
@app.get("/analytics/plant-oee")
def plant_oee(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    return calculate_oee_metrics(records)


# =========================
# MACHINE OEE
# =========================
@app.get("/analytics/machine-oee")
def machine_oee(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    grouped = group_by_machine(records)

    return [
        {"machine_id": m, **calculate_oee_metrics(r)}
        for m, r in grouped.items()
    ]


# =========================
# DAILY TREND
# =========================
@app.get("/analytics/daily-trend")
def daily_trend(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    daily = defaultdict(list)

    for r in records:
        day = r["timestamp"].strftime("%Y-%m-%d")
        daily[day].append(r)

    return [
        {"date": d, **calculate_oee_metrics(r)}
        for d, r in sorted(daily.items())
    ]


# =========================
# SHIFT OEE
# =========================
@app.get("/analytics/shift-oee")
def shift_oee(start_date: datetime, end_date: datetime):

    records = db.find("production_records", {
        "timestamp": {"$gte": start_date, "$lte": end_date}
    })

    shifts = defaultdict(list)

    for r in records:
        shift = get_shift(r["timestamp"].hour)
        shifts[shift].append(r)

    return {
        shift: calculate_oee_metrics(data)
        for shift, data in shifts.items()
    }
# ===================
# Update record
#====================

@app.post("/records/{record_id}")
def update_record(record_id: str, payload: Dict[str, Any]):

    # remove _id if user accidentally sends it
    if "_id" in payload:
        payload.pop("_id")

    result = db.collection.update_one(
        {"_id": ObjectId(record_id)},
        {"$set": payload}
    )

    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Record not found")

    return {
        "message": "Record updated successfully",
        "updated_fields": list(payload.keys())
    }

# ===========================
# CREATE USER ENDPOINT
# =============================
@app.post("/users")
def create_user(user: User):

    user_data = user.model_dump()
    user_data["password"] = hash_password(user.password)

    db.insert("users", user_data)

    return {"message": "user created"}


#==================
# LOGIN ENDPOINT
#====================

@app.post("/login")
def login(user: LoginRequest):

    db_user = db.find_one("users", {"username": user.username})

    if not db_user:
        raise HTTPException(status_code=401, detail="Invalid user")

    if "password" not in db_user:
        raise HTTPException(status_code=500, detail="User password missing in DB")

    if not verify_password(user.password, db_user["password"]):
        raise HTTPException(status_code=401, detail="Wrong password")

    return {
        "username": db_user["username"],
        "role": db_user.get("role", "viewer")
    }

#========================================
# CHECK OFFLINE/ONLINE MACHINE STATUS
#========================================

@app.get("/health")
def health():

    records = db.find(
        "production_records",
        {},
    )

    if not records:
        return {
            "status": "offline",
            "message": "No production data"
        }

    latest = max(records, key=lambda x: x["timestamp"])

    return {
        "status": "online",
        "last_seen": latest["timestamp"]
    }

# =========================
# WEBSOCKET
# =========================
@app.websocket("/ws/oee")
async def ws(websocket: WebSocket):

    await manager.connect(websocket)

    try:
        while True:
            await asyncio.sleep(1)
    except:
        manager.disconnect(websocket)