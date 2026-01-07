import time
import pymongo
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import seaborn as sns
import pandas as pd

# -----------------------------
# MongoDB Connection
# -----------------------------
client = pymongo.MongoClient("mongodb://localhost:27017/")
db = client["crowd_monitoring"]
collection = db["frame_counts"]

# -----------------------------
# Style Settings
# -----------------------------
sns.set_theme(style="darkgrid")
plt.rcParams.update({
    "font.size": 11,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 14,
    "axes.labelsize": 11,
    "figure.facecolor": "#1E1E1E",
    "axes.facecolor": "#2B2B2B",
    "text.color": "white",
    "axes.labelcolor": "white",
    "xtick.color": "white",
    "ytick.color": "white",
    "axes.edgecolor": "white"
})

# -----------------------------
# Figure Setup
# -----------------------------
fig = plt.figure(figsize=(14, 6))
gs = fig.add_gridspec(2, 3, height_ratios=[2, 1])

ax_line = fig.add_subplot(gs[0, :2])
ax_bar = fig.add_subplot(gs[0, 2])
ax_pie = fig.add_subplot(gs[1, 0])
ax_meta = fig.add_subplot(gs[1, 1:])
fig.suptitle("📊 Real-time Crowd Analytics Dashboard", fontsize=16, fontweight="bold", color="#00FFAA")

# -----------------------------
# Data Fetch Function
# -----------------------------
def fetch_latest_data():
    data = list(collection.find().sort("frame", -1).limit(50))
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    return df

# -----------------------------
# Update Function
# -----------------------------
def update(frame):
    df = fetch_latest_data()
    if df.empty:
        return

    latest = df.iloc[-1]
    frame_no = latest.get("frame", 0)
    yolo_count = latest.get("yolo_count", 0)
    csrnet_count = latest.get("csrnet_count", 0)
    weapon_types = latest.get("weapon_types", {})

    # --- YOLO vs CSRNet Line Plot ---
    ax_line.clear()
    ax_line.plot(df["frame"], df["yolo_count"], "o-", color="#00BFFF", label="YOLO Count", linewidth=2, markersize=6)
    ax_line.plot(df["frame"], df["csrnet_count"], "x-", color="#32CD32", label="CSRNet Count", linewidth=2, markersize=6)
    ax_line.set_title("Crowd Count Over Time", pad=10, color="#FFD700")
    ax_line.set_xlabel("Frame")
    ax_line.set_ylabel("Count")
    ax_line.legend()
    ax_line.grid(alpha=0.3)

    # --- Weapon Distribution ---
    ax_bar.clear()
    if isinstance(weapon_types, dict) and weapon_types:
        ax_bar.bar(weapon_types.keys(), weapon_types.values(), color="#FF4C4C", edgecolor="white", width=0.5)
    else:
        ax_bar.text(0.5, 0.5, "No weapons detected", ha="center", va="center", fontsize=12, color="gray")
    ax_bar.set_title("Weapon Distribution", color="#FFD700")

    # --- Crowd Density Pie ---
    ax_pie.clear()
    total_people = latest.get("yolo_count", 0)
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

    # --- Metadata Panel ---
    ax_meta.clear()
    ax_meta.axis("off")
    text = (
        f"🕓 Last Frame: {frame_no}\n\n"
        f"👥 YOLO Count: {yolo_count}\n"
        f"🧠 CSRNet Count: {csrnet_count}\n"
        f"🔫 Weapons Detected: {sum(weapon_types.values()) if isinstance(weapon_types, dict) else 0}\n\n"
        f"⏱ Updated: {time.strftime('%H:%M:%S')}"
    )
    ax_meta.text(0.05, 0.6, text, fontsize=13, color="white", va="center", ha="left",
                 bbox=dict(facecolor="#333", alpha=0.4, boxstyle="round,pad=0.5"))

    plt.tight_layout(rect=[0, 0, 1, 0.95])

# -----------------------------
# Animation
# -----------------------------
ani = FuncAnimation(fig, update, interval=3000)
plt.show()
