import time
import streamlit as st
import pandas as pd
from pymongo import MongoClient

# -----------------------------
# Streamlit Config
# -----------------------------
st.set_page_config(
    page_title="Crowd Monitoring Dashboard",
    layout="wide",
    page_icon="📊"
)

st.title("📊 Real-time Crowd Monitoring Dashboard")
st.caption("Visualization-only agent (MongoDB read-only)")

# -----------------------------
# MongoDB Connection
# -----------------------------
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "crowd_monitoring"
COLLECTION_NAME = "frame_counts"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

# -----------------------------
# Sidebar Controls
# -----------------------------
st.sidebar.header("Controls")
refresh_rate = st.sidebar.slider("Refresh interval (seconds)", 1, 10, 3)
max_frames = st.sidebar.slider("Frames to display", 10, 200, 50)

# -----------------------------
# Data Fetch Function
# -----------------------------
# @st.cache_data(ttl=2)
# def fetch_data(limit):
#     data = list(collection.find().sort("frame", -1).limit(limit))
#     if not data:
#         return pd.DataFrame()
#     df = pd.DataFrame(data).sort_values("frame")
#     return df
@st.cache_data(ttl=2)
def fetch_data(limit):
    data = list(collection.find().sort("_id", -1).limit(limit))
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    return df.sort_values("_id")


# -----------------------------
# Auto-refresh Loop
# -----------------------------
placeholder = st.empty()

while True:
    with placeholder.container():
        df = fetch_data(max_frames)

        if df.empty:
            st.warning("No data available yet. Start hugging.py")
        else:
            latest = df.iloc[-1]

            # -----------------------------
            # KPI Metrics
            # -----------------------------
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("👥 YOLO Count", int(latest.get("yolo_count", 0)))
            c2.metric("🧠 CSRNet Count", int(latest.get("csrnet_count", 0)))
            c3.metric("🔫 Weapons", int(latest.get("weapon_count", 0)))
            c4.metric("🕓 Frame", int(latest.get("frame", 0)))

            st.divider()

            # -----------------------------
            # Line Chart
            # -----------------------------
            st.subheader("Crowd Count Over Time")
            chart_df = df[["frame", "yolo_count", "csrnet_count"]].set_index("frame")
            st.line_chart(chart_df)

            # -----------------------------
            # Weapon Distribution
            # -----------------------------
            st.subheader("Weapon Distribution")
            weapon_types = latest.get("weapon_types", {})
            if isinstance(weapon_types, dict) and weapon_types:
                wdf = pd.DataFrame.from_dict(weapon_types, orient="index", columns=["count"])
                st.bar_chart(wdf)
            else:
                st.info("No weapons detected")

            # -----------------------------
            # Latest Caption
            # -----------------------------
            st.subheader("Latest Scene Caption")
            caption = latest.get("scene_description")
            if caption:
                st.success(caption)
            else:
                st.write("No caption available yet")

            # -----------------------------
            # Snapshot Preview
            # -----------------------------
            snapshot_path = latest.get("snapshot_path")
            if snapshot_path:
                st.subheader("Latest Snapshot")
                st.image(snapshot_path, use_container_width=True)

    time.sleep(refresh_rate)
