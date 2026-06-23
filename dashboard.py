import streamlit as st
import requests
import pandas as pd

API_URL = "http://127.0.0.1:8000/records"

st.title("🏭 OEE Industrial Monitoring Dashboard")

# Fetch data from backend
def load_data():
    response = requests.get(API_URL)
    data = response.json()
    return pd.DataFrame(data)

df = load_data()

# Convert MongoDB _id safely (if exists)
if "_id" in df.columns:
    df = df.drop(columns=["_id"])

# Sidebar filters
st.sidebar.header("Filters")
machine_filter = st.sidebar.multiselect(
    "Select Machine",
    df["machine_id"].unique(),
    default=df["machine_id"].unique()
)

filtered_df = df[df["machine_id"].isin(machine_filter)]

# -------------------------
# KPI SECTION (INDUSTRIAL STYLE)
# -------------------------

st.subheader("📊 Key Performance Indicators")

total_records = len(filtered_df)
avg_quality = filtered_df["good_units"].sum() / filtered_df["total_units"].sum()
avg_utilization = filtered_df["operating_time"].sum() / filtered_df["planned_time"].sum()

col1, col2, col3 = st.columns(3)

col1.metric("Total Records", total_records)
col2.metric("Avg Quality", f"{avg_quality:.2%}")
col3.metric("Utilization", f"{avg_utilization:.2%}")

# -------------------------
# MACHINE PERFORMANCE VIEW
# -------------------------

st.subheader("🏭 Machine Comparison")

machine_group = filtered_df.groupby("machine_id").agg({
    "operating_time": "sum",
    "planned_time": "sum",
    "total_units": "sum",
    "good_units": "sum"
})

machine_group["availability"] = machine_group["operating_time"] / machine_group["planned_time"]
machine_group["quality"] = machine_group["good_units"] / machine_group["total_units"]

st.dataframe(machine_group)

# -------------------------
# RAW DATA
# -------------------------

st.subheader("📦 Raw Production Data")
st.dataframe(filtered_df)