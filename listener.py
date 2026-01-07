import time
from pymongo import MongoClient
from communi import communication_trigger

# -----------------------------
# CONFIGURATION
# -----------------------------
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "crowd_monitoring"
COLLECTION_NAME = "frame_counts"

CROWD_THRESHOLD = 40        # adjust as needed
POLL_INTERVAL = 3           # seconds

# -----------------------------
# MongoDB setup
# -----------------------------
client = MongoClient(MONGO_URI)
db = client[DB_NAME]
collection = db[COLLECTION_NAME]

print("🚨 Alert listener started...")

while True:
    # ---------------------------------
    # 1. CROWD SURGE + WEAPON ALERTS
    # ---------------------------------
    latest = collection.find_one(sort=[("frame", -1)])

    if latest:
        crowd_count = latest.get("csrnet_count") or latest.get("yolo_count", 0)
        weapon_count = latest.get("weapon_count", 0)

        # Crowd surge alert
        if crowd_count is not None:
            communication_trigger(
                crowd_count=crowd_count,
                threshold=CROWD_THRESHOLD
            )

        # Weapon alert
        if weapon_count > 0:
            communication_trigger(weapon_detected=True)

    # ---------------------------------
    # 2. CAPTION-BASED ALERTS
    # ---------------------------------
    caption_docs = collection.find({
        "scene_description": {"$exists": True},
        "caption_alerted": False
    })

    for doc in caption_docs:
        caption = doc.get("scene_description")
        if caption:
            communication_trigger(caption=caption)

            # mark caption as alerted
            collection.update_one(
                {"_id": doc["_id"]},
                {"$set": {"caption_alerted": True}}
            )

    time.sleep(POLL_INTERVAL)
