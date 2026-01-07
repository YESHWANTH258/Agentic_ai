import time
import pandas as pd
from pymongo import MongoClient
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from datetime import datetime

# -------------------------------
# MongoDB Connection
# -------------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["crowd_monitoring"]
collection = db["frame_counts"]

# -------------------------------
# Figure Setup
# -------------------------------
plt.style.use("dark_background")
fig, axes = plt.subplots(2, 2, figsize=(12, 7))
(ax_line, ax_bar), (ax_pie, ax_meta) = axes

fig.suptitle("🎥 Real-Time Crowd Analytics Dashboard", fontsize=16, color="#FFD700", fontweight="bold")

# -------------------------------
# Fetch Latest Data Function
# -------------------------------
def fetch_latest_data_safe(limit=100):
    """
    Fetch latest MongoDB documents safely and normalize keys.
    """
    docs = list(collection.find().sort("timestamp", -1).limit(limit))
    if not docs:
        return pd.DataFrame()

    df = pd.DataFrame(docs)

    # Normalize possible field names
    df = df.rename(columns={
        "yolo_people_count": "yolo_count",
        "yolo_people": "yolo_count",
        "people_count": "yolo_count",
        "csrnet_people_count": "csrnet_count",
        "csrnet_people": "csrnet_count",
        "weapons_count": "weapon_count",
        "weapons": "weapon_types",
        "frame_no": "frame",
        "timestamp": "timestamp",
    })

    # Ensure important columns exist
    for col in ["frame", "yolo_count", "csrnet_count", "weapon_count", "weapon_types", "timestamp"]:
        if col not in df.columns:
            df[col] = None

    # Convert numerics
    df["yolo_count"] = pd.to_numeric(df["yolo_count"], errors="coerce")
    df["csrnet_count"] = pd.to_numeric(df["csrnet_count"], errors="coerce")
    df["weapon_count"] = pd.to_numeric(df["weapon_count"], errors="coerce")

    # Convert timestamp to datetime
    df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")

    # Sort ascending by time or frame
    if not df["timestamp"].isnull().all():
        df = df.sort_values("timestamp")
    else:
        df["frame"] = pd.to_numeric(df["frame"], errors="coerce").fillna(0).astype(int)
        df = df.sort_values("frame")

    # Forward/backfill missing values
    df["yolo_count"] = df["yolo_count"].fillna(method="ffill").fillna(0)
    df["csrnet_count"] = df["csrnet_count"].fillna(method="ffill").fillna(0)
    df["weapon_count"] = df["weapon_count"].fillna(method="ffill").fillna(0)

    return df


# -------------------------------
# Update Function for Animation
# -------------------------------
def update(frame):
    df = fetch_latest_data_safe(limit=200)
    if df.empty:
        return

    latest = df.iloc[-1]
    frame_no = int(latest.get("frame", 0))
    yolo_count = int(latest.get("yolo_count", 0))
    csrnet_count_val = int(latest.get("csrnet_count", 0))
    weapon_types = latest.get("weapon_types", {}) if isinstance(latest.get("weapon_types", {}), dict) else {}

    # Debug print (optional)
    # print(f"[{datetime.now().strftime('%H:%M:%S')}] Frame {frame_no} | YOLO={yolo_count}, CSRNet={csrnet_count_val}")

    # -------------------------------
    # Line Chart: YOLO vs CSRNet
    # -------------------------------
    ax_line.clear()
    ax_line.plot(df["frame"], df["yolo_count"], "o-", color="#00BFFF", label="YOLO Count", linewidth=2, markersize=6)
    ax_line.plot(df["frame"], df["csrnet_count"], "x-", color="#32CD32", label="CSRNet Count", linewidth=2, markersize=6)
    ax_line.set_title("Crowd Count Over Time", pad=10, color="#FFD700")
    ax_line.set_xlabel("Frame")
    ax_line.set_ylabel("Count")
    ax_line.legend()
    ax_line.grid(alpha=0.25)

    # -------------------------------
    # Bar Chart: Weapon Distribution
    # -------------------------------
    ax_bar.clear()
    if weapon_types:
        wt = {k: int(v) for k, v in weapon_types.items() if isinstance(v, (int, float, str))}
        ax_bar.bar(wt.keys(), wt.values(), color="#FF4C4C", edgecolor="white", width=0.6)
    else:
        ax_bar.text(0.5, 0.5, "No weapons detected", ha="center", va="center", fontsize=12, color="gray")
    ax_bar.set_title("Weapon Distribution", color="#FFD700")

    # -------------------------------
    # Pie Chart: Crowd Density Level
    # -------------------------------
    ax_pie.clear()
    total_people = yolo_count
    if total_people > 40:
        level = "High"
        colors = ["#FF4444"]
    elif total_people > 20:
        level = "Medium"
        colors = ["#FFA500"]
    else:
        level = "Low"
        colors = ["#00FA9A"]

    ax_pie.pie([1], labels=[f"{level} Density"], colors=colors, autopct="%1.0f%%", textprops={"color": "black"})
    ax_pie.set_title("Crowd Density Status", color="#FFD700")

    # -------------------------------
    # Metadata Panel
    # -------------------------------
    ax_meta.clear()
    ax_meta.axis("off")
    text = (
        f"🕓 Last Frame: {frame_no}\n\n"
        f"👥 YOLO Count: {yolo_count}\n"
        f"🧠 CSRNet Count: {csrnet_count_val}\n"
        f"🔫 Weapons Detected: {sum(weapon_types.values()) if weapon_types else 0}\n\n"
        f"⏱ Updated: {time.strftime('%H:%M:%S')}"
    )
    ax_meta.text(0.05, 0.6, text, fontsize=13, color="white", va="center", ha="left",
                 bbox=dict(facecolor="#333", alpha=0.4, boxstyle="round,pad=0.5"))

    plt.tight_layout(rect=[0, 0, 1, 0.95])


# -------------------------------
# Animation
# -------------------------------
ani = FuncAnimation(fig, update, interval=2000, cache_frame_data=False)

plt.show()
