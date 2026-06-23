import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go
import time
from main_function import load_latest_kpi, logout_user, login, get_current_user, load_kpi, load_historian, load_kpi_history, check_system_status, get_last_seen
from report_export import export_machine_pdf
import tempfile
import os

API = "http://127.0.0.1:8000"

# -----------------------
# PAGE CONFIG
# -----------------------
st.set_page_config(

    page_title = ("OEE LIVE DASHBOARD"),
    page_icon= ("🏭"),
    layout="wide",
    initial_sidebar_state = "expanded"
)
# -----------------------
# SESSION INIT
# -----------------------
if "page" not in st.session_state:
    st.session_state.page = "KPI Dashboard"

if "selected_kpi" not in st.session_state:
    st.session_state.selected_kpi = "AR"

if "machine" not in st.session_state:
    st.session_state.machine = "All"

if "user" not in st.session_state:
    st.session_state.user = None

if "confirm_delete" not in st.session_state:
    st.session_state.confirm_delete = False

if "delete_rows" not in st.session_state:
    st.session_state.delete_rows = []

#==========================
# DELETE CONFIRMATION
#===========================
@st.dialog("⚠️ Confirm Deletion")
def confirm_delete(selected_rows, df):
    st.warning("Are you sure you want to delete this record(s)? This cannot be undone.")

    col1, col2 = st.columns(2)

    if col1.button("Yes, Delete"):
        for i in selected_rows:
            record_id = df.iloc[i]["_id"]
            requests.delete(f"http://127.0.0.1:8000/records/{record_id}")

        st.success("Deleted successfully")

        st.session_state.confirm_delete = False
        st.session_state.delete_rows = []

        st.rerun()

    if col2.button("Cancel"):
        st.info("Deletion cancelled")

        st.session_state.confirm_delete = False
        st.session_state.delete_rows = []

        st.rerun()

#==========================
# SIDE BAR
#==========================
user = get_current_user(st.session_state.user)

with st.sidebar:

    st.title("🏭 OEE System")

    if check_system_status():
        st.success("🟢 SYSTEM ONLINE")
    else:
        st.error("🔴 SYSTEM OFFLINE")

    last_seen = get_last_seen()

    if last_seen:
        last_seen_dt = datetime.fromisoformat(last_seen)
        st.caption(f"Last Update: {last_seen_dt.strftime('%d-%m-%Y %H:%M:%S')}")

    if user:
        st.markdown(f"👤 **{user['username']}**")
        st.caption(f"Role: {user['role']}")

        if st.button("🚪 Logout"):
            logout_user()


    st.divider()

    # -----------------------
    # CONTAINER BUTTON MENU
    # -----------------------

    if st.button("KPI Dashboard", width='stretch'):
        st.session_state.page = "KPI Dashboard"

    if st.button("Historian", width='stretch'):
        st.session_state.page = "Historian"

    if st.button("Settings", width='stretch'):
        st.session_state.page = "Settings"

    st.divider()

    machine = st.selectbox("Machine", ["All", "M1", "M2", "M3"])

# #Hide Streamlit UI
st.markdown("""
<style>
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}

/* hide toolbar items only */
header [data-testid="stStatusWidget"] {
    display: none;
}
            
/* Hide Deploy button*/
header [data-testid="stAppDeployButton"] {
    display: none;
}
</style>
""", unsafe_allow_html=True)


# =======================
# LOGIN PAGE
# =======================
if st.session_state.user is None:

    st.title("🔐 SCADA LOGIN")

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")

    if st.button("Login"):

        if login(username, password):
            st.success("Login successful")
            st.rerun()
        else:
            st.error("Invalid credentials")

    st.stop()

# -----------------------
# TIME RANGE
# -----------------------
end = datetime.utcnow()
start = end - timedelta(hours=6)


# -----------------------
# TABS
# -----------------------
# tab1, tab2 = st.tabs(["📊 KPI Dashboard", "📜 Historian"])

# =====================================================
# TAB 1 - KPI DASHBOARD
# =====================================================
st.header ("🏭 Woody Brothers Company Wood Specialist Machine")

if st.session_state.page == "KPI Dashboard":

    kpi = load_latest_kpi()
    st.subheader("📊 KPI Dashboard")


    if kpi:
        col1, col2, col3, col4 = st.columns(4)

        if col1.button(f"Availability\n{(kpi['availability']*100):.1f}%"):
            st.session_state.selected_kpi = "AR"

        if col2.button(f"Performance\n{(kpi['performance']*100):.1f}%"):
            st.session_state.selected_kpi = "PR"

        if col3.button(f"Quality\n{(kpi['quality']*100):.1f}%"):
            st.session_state.selected_kpi = "QR"

        if col4.button(f"OEE\n{(kpi['oee']*100):.1f}%"):
            st.session_state.selected_kpi = "OEE"

    else:
        st.error("No KPI data")

    # -----------------------
    # KPI HISTORY GRAPH
    # -----------------------
    # st.subheader(f"📈 {st.session_state.selected_kpi} Trend")

    history = load_kpi_history(start, end)

    if history:

        df = pd.DataFrame(history)

        # -----------------------
        # SAFE TIMESTAMP FIX
        # -----------------------
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
        df = df.dropna(subset=["timestamp"])
        df["timestamp"] = df["timestamp"].dt.tz_convert(None)

        # convert %
        df["AR"] = df["AR"] * 100
        df["PR"] = df["PR"] * 100
        df["QR"] = df["QR"] * 100

        # OEE fallback if needed
        df["OEE"] = (df["AR"] * df["PR"] * df["QR"]) / 10000

        # Filter data according to machine ID
        if "machine_id" in df.columns and machine != "All":
            df = df[df["machine_id"] == machine]

        df = df.sort_values("timestamp")

        # -----------------------
        # PLOTLY GRAPH
        # -----------------------
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=df["timestamp"],
            y=df[st.session_state.selected_kpi],
            mode="lines+markers",
            name=st.session_state.selected_kpi
        ))

        fig.update_layout(
            title=f"{st.session_state.selected_kpi} Trend",
            xaxis_title="Time",
            yaxis_title="Percentage (%)",
            hovermode="x unified"
        )

        # Y-axis scaling (optional)
        if st.session_state.selected_kpi == "QR":
            fig.update_yaxes(range = [90, 100])

        elif st.session_state.selected_kpi != "OEE":
            fig.update_yaxes(range=[60, 100])

        
        st.plotly_chart(fig, use_container_width=True)

    else:
        st.warning("No KPI history data")

# =====================================================
# TAB 2 - HISTORIAN (SCADA DRILL-DOWN)
# =====================================================

elif st.session_state.page == "Historian":

    st.subheader("📊 Production Historian")

    data = load_historian(start, end)

    if data:

        df = pd.DataFrame(data)

        # -----------------------
        # SAFE TIMESTAMP HANDLING
        # -----------------------
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce", utc=True)
        df = df.dropna(subset=["timestamp"])
        df["timestamp"] = df["timestamp"].dt.tz_convert(None)

        # -----------------------
        # OEE CALCULATION
        # -----------------------
        df["oee"] = (
            (df["good_units"] / df["total_units"].replace(0, 1)) *
            (df["operating_time"] / df["planned_time"].replace(0, 1))
        ).round(4)

        # -----------------------
        # MACHINE FILTER
        # -----------------------
        if machine != "All" and "machine_id" in df.columns:
            df = df[df["machine_id"] == machine]

        df = df.sort_values("timestamp", ascending=False)

        # =====================================================
        # SCADA LAYOUT
        # =====================================================
        col1, col2 = st.columns([2, 1])

        with col1:
            st.markdown(f"### 📋 Production Log - {machine}")

            event = st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="multi-row",
            key="hist_table"
            )

        with col2:
            st.markdown("### 🔍 Detail Panel")

            selected_rows = st.session_state.get("hist_table", {}).get("selection", {}).get("rows", [])

            if selected_rows:

                row = df.iloc[selected_rows[0]]
                record_id = row.get("_id")
                # if st.session_state.user["role"] == "admin":
                #     st.divider()
                
                st.subheader("✏️ Edit Record")

                new_good = st.number_input("Good Units", value=int(row["good_units"]))
                new_defect = st.number_input("Defective Units", value=int(row["defective_units"]))
                new_operating = st.number_input("Operating Time", value=float(row["operating_time"]))
                if st.session_state.user["role"] == "admin":

                    if st.button("💾 Save Changes"):

                        payload = {
                            "good_units": new_good,
                            "defective_units": new_defect,
                            "operating_time": new_operating
                        }

                        requests.post(
                            f"http://127.0.0.1:8000/records/{record_id}",
                            json=payload
                        )

                        st.success("Record updated")
                        st.rerun()
                    if col2.button("🗑️ Delete Row"):
                        confirm_delete(selected_rows, df)
                
                else:
                     st.warning("Read-only mode (viewer account)")
            else:
                st.info("Select a row to edit")

        if st.button("📄 Export Machine PDF"):

            filtered_df = df.copy()

            machine_id = machine

            # create temp file
            tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")

            file_path = export_machine_pdf(
                tmp_file.name,
                machine_id,
                filtered_df
            )

            with open(file_path, "rb") as f:
                st.download_button(
                    label="⬇️ Download PDF",
                    data=f,
                    file_name=f"{machine_id}_OEE_Report.pdf",
                    mime="application/pdf"
                )

    else:
        st.warning("No historian data found")
