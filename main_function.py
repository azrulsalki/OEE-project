import requests
import pandas as pd
from datetime import datetime
import streamlit as st

API = "http://127.0.0.1:8000"

# -----------------------
# API CALLS
# -----------------------
def load_kpi():
    try:
        r = requests.get("http://127.0.0.1:8000/analytics/kpi", timeout=5)
        return r.json()
    except:
        return None

def load_latest_kpi():

    try:
        r = requests.get(
            f"{API}/analytics/kpi-latest",
            timeout=5
        )

        return r.json()

    except:
        return None


def load_kpi_history(start, end):
    try:
        r = requests.get(
            "http://127.0.0.1:8000/analytics/kpi-history",
            params={
                "start_date": start.isoformat(),
                "end_date": end.isoformat()
            },
            timeout=10
        )
        return r.json()
    except:
        return []


def load_historian(start, end):
    try:
        r = requests.get(
            "http://127.0.0.1:8000/analytics/historian",
            params={
                "start_date": start.isoformat(),
                "end_date": end.isoformat()
            },
            timeout=10
        )
        return r.json()
    except:
        return []
    

#============================
#STATUS CHECK
#=============================
    
def check_system_status(): #Check Machine offline/online status

    try:
        r = requests.get(
            "http://127.0.0.1:8000/health",
            timeout=2
        )

        data = r.json()

        if data["status"] != "online":
            return False

        last_seen = pd.to_datetime(data["last_seen"], utc=True)

        age = datetime.utcnow() - last_seen.replace(tzinfo=None)

        # Consider offline if no data received for 60 seconds
        return age.total_seconds() < 15

    except:
        return False
    
def get_last_seen():

    try:
        r = requests.get(
            "http://127.0.0.1:8000/health",
            timeout=2
        )

        return r.json().get("last_seen")

    except:
        return None
    
# =========================
# GET CURRENT USER
# =========================
def get_current_user(session_user: dict):
    """
    Accepts st.session_state.user and returns safe formatted data
    """

    if not session_user:
        return None

    return {
        "username": session_user.get("username"),
        "role": session_user.get("role", "viewer")
    }

# =======================
# LOGIN FUNCTION
# =======================
def login(username, password):
    r = requests.post(f"{API}/login", json={
        "username": username,
        "password": password
    })

    if r.status_code == 200:
        st.session_state.user = r.json()
        return True
    return False

def logout_user():
    """Clear session user and logout"""
    st.session_state.user = None
    st.rerun()