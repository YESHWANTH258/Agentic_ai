import time
import streamlit as st
import pandas as pd
from pymongo import MongoClient
import os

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
# Fetch recent frames
# -----------------------------
@st.cache_data(ttl=2)
def fetch_recent_frames(limit):
    data = list(collection.find().sort("frame", -1).limit(limit))
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data).sort_values("frame")
    return df

# -----------------------------
# Fetch latest caption
# -----------------------------
def fetch_latest_caption():
    doc = collection.find_one(
        {"scene_description": {"$exists": True}},
        sort=[("caption_timestamp", -1)]
    )
    if doc:
        return doc.get("scene_description", "No caption yet")
    return "No caption yet"

# -----------------------------
# Auto-refresh container
# -----------------------------
placeholder = st.empty()

while True:
    with placeholder.container():
        df = fetch_recent_frames(max_frames)

        if df.empty:
            st.warning("No data available yet. Start your monitoring agents.")
        else:
            latest = df.iloc[-1]

            # -----------------------------
            # KPI Metrics
            # -----------------------------
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("👥 YOLO Count", int(latest.get("yolo_count", 0)))
            c2.metric("🧠 CSRNet Count", int(latest.get("csrnet_count", 0)))
            c3.metric("🔫 Weapons Detected", int(latest.get("weapon_count", 0)))
            c4.metric("🕓 Frame", int(latest.get("frame", 0)))

            st.divider()

            # -----------------------------
            # Line Chart: YOLO vs CSRNet
            # -----------------------------
            st.subheader("Crowd Count Over Time")
            chart_df = df[["frame", "yolo_count", "csrnet_count"]].set_index("frame")
            st.line_chart(chart_df)

            # -----------------------------
            # Latest Caption
            # -----------------------------
            st.subheader("📝 Latest Scene Caption")
            caption = fetch_latest_caption()
            st.success(caption)

            # -----------------------------
            # Latest Snapshot
            # -----------------------------
            snapshot_path = latest.get("snapshot_path")
            if snapshot_path and os.path.exists(snapshot_path):
                st.subheader("📸 Latest Snapshot")
                st.image(snapshot_path.replace("\\", "/"), use_column_width=True)
            else:
                st.info("No snapshot available")

    time.sleep(refresh_rate)
