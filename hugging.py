import cv2
import threading
import time
import os
from ultralytics import YOLO
from lwcc import LWCC
from pymongo import MongoClient
from communi import communication_trigger 
import subprocess
subprocess.Popen(["python", "caption1.py"]) # <- uses your existing file

# -----------------------------
# Config
# -----------------------------
VIDEO_PATH = r"C:\Users\yeshwanth\Downloads\crowd_videos\pexels-timo-volz-5544073 (1080p).mp4"
YOLO_PEOPLE_WEIGHTS = "yolov8x.pt"
YOLO_WEAPON_WEIGHTS = r"C:\Users\yeshwanth\OneDrive\Desktop\PROJECTS\agentic_ai_crowd_system\runs\detect\train6\weights\best.pt"
CSRNET_MODEL_WEIGHTS = "SHA"

SNAPSHOT_FOLDER = "snapshots"
TEMP_PATH = "temp_frame.jpg"
os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)

# Alert settings
CROWD_THRESHOLD = 50          # change as needed
CROWD_ALERT_COOLDOWN = 60     # seconds between crowd alerts
WEAPON_ALERT_COOLDOWN = 30    # seconds between weapon alerts
CAPTION_POLL_INTERVAL = 5     # seconds to poll MongoDB for caption updates

# -----------------------------
# MongoDB setup
# -----------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["crowd_monitoring"]
collection = db["frame_counts"]

# -----------------------------
# Models
# -----------------------------
yolo_people_model = YOLO(YOLO_PEOPLE_WEIGHTS)
yolo_weapon_model = YOLO(YOLO_WEAPON_WEIGHTS)

# -----------------------------
# Shared variables & locks
# -----------------------------
csrnet_count = 0
csrnet_running = False
lock = threading.Lock()
frame_count = 0

# last alert times to avoid spam
last_alert_times = {
    "crowd": 0,
    "weapon": 0,
    "caption": {}
}

# -----------------------------
# CSRNet async function
# -----------------------------
def run_csrnet(frame, frame_number):
    global csrnet_count, csrnet_running
    csrnet_running = True
    try:
        cv2.imwrite(TEMP_PATH, frame)
        count = LWCC.get_count(
            TEMP_PATH,
            model_name="CSRNet",
            model_weights=CSRNET_MODEL_WEIGHTS,
            resize_img=False
        )
        with lock:
            csrnet_count = int(count)
        print(f"[CSRNet] Frame {frame_number} count: {csrnet_count}")
    except Exception as e:
        print(f"[CSRNet Error] {e}")
    finally:
        csrnet_running = False

# -----------------------------
# Background: Poll MongoDB for captions and trigger alert once per doc
# -----------------------------
def caption_polling_worker():
    """
    Polls for documents that have a scene_description and have not been alerted yet.
    When found, checks for suspicious words and triggers communication_trigger(caption=...).
    Marks document with 'caption_alerted': True to avoid re-alerting.
    """
    suspicious_keywords = [
        "fight", "violence", "weapon", "knife", "gun", "running",
        "chaos", "stampede", "panic", "injured", "blood", "danger", "attack"
    ]

    while True:
        try:
            # Find docs with scene_description that are not yet flagged as alerted
            docs = list(collection.find({
                "scene_description": {"$exists": True, "$ne": None},
                "caption_alerted": {"$ne": True}
            }).limit(50))

            for doc in docs:
                caption = str(doc.get("scene_description", "")).lower()
                # check suspicious keywords
                if any(k in caption for k in suspicious_keywords):
                    doc_id = doc.get("_id")
                    # Avoid duplicate alerts per document by storing timestamp key
                    last_time = last_alert_times["caption"].get(str(doc_id))
                    now = time.time()
                    # If not alerted recently for this doc, trigger and mark
                    if not last_time or now - last_time > 1:
                        print(f"[Caption Alert] suspicious caption found for doc {doc_id}: {caption}")
                        communication_trigger(caption=doc.get("scene_description", ""))
                        # update last_alert_times and mark in DB
                        last_alert_times["caption"][str(doc_id)] = now
                        collection.update_one({"_id": doc_id}, {"$set": {"caption_alerted": True}})
                else:
                    # If not suspicious, mark as processed to avoid re-checking forever
                    collection.update_one({"_id": doc["_id"]}, {"$set": {"caption_alerted": True}})
        except Exception as e:
            print(f"[Caption Polling Error] {e}")

        time.sleep(CAPTION_POLL_INTERVAL)

# Start caption polling worker in background
caption_thread = threading.Thread(target=caption_polling_worker, daemon=True)
caption_thread.start()
print("[Caption Poller] Started background caption polling worker.")

# -----------------------------
# Video input
# -----------------------------
cap = cv2.VideoCapture(VIDEO_PATH)
if not cap.isOpened():
    raise RuntimeError(f"Could not open video: {VIDEO_PATH}")

SNAPSHOT_INTERVAL = 10   # save snapshot every N frames
CSRNET_INTERVAL = 10     # run CSRNet every N frames

# -----------------------------
# Main loop
# -----------------------------
try:
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # --- YOLO people detection ---
        results = yolo_people_model(frame, conf=0.09)
        # annotated_frame will be used for display and drawing; clone to keep original for crops
        annotated_frame = results[0].plot() if hasattr(results[0], "plot") else frame.copy()

        yolo_people_count = 0
        person_boxes = []

        if results[0].boxes is not None:
            for i, box in enumerate(results[0].boxes):
                if int(box.cls[0]) == 0:  # person class
                    yolo_people_count += 1
                    x1, y1, x2, y2 = map(int, box.xyxy[0])
                    person_boxes.append((x1, y1, x2, y2))

        # --- Weapon detection per person ---
        weapon_count = 0
        weapon_types = {}
        detected_weapons = []

        for (x1, y1, x2, y2) in person_boxes:
            # safe crop bounds
            y1c, y2c = max(0, y1), min(frame.shape[0], y2)
            x1c, x2c = max(0, x1), min(frame.shape[1], x2)
            crop = frame[y1c:y2c, x1c:x2c]

            if crop.size == 0:
                continue

            # Run weapon detector
            wres = yolo_weapon_model(crop, conf=0.25)

            if wres[0].boxes is not None:
                for wbox in wres[0].boxes:
                    cls_idx = int(wbox.cls[0])
                    cls_name = yolo_weapon_model.model.names[cls_idx]
                    weapon_count += 1
                    weapon_types[cls_name] = weapon_types.get(cls_name, 0) + 1
                    detected_weapons.append(cls_name)

                    # Draw weapon bounding box on annotated_frame (offset by person crop)
                    wx1, wy1, wx2, wy2 = map(int, wbox.xyxy[0])
                    # compute on annotated_frame coordinates:
                    # if annotated_frame came from results[0].plot(), coordinates are same as frame coords
                    cv2.rectangle(annotated_frame, (x1 + wx1, y1 + wy1),
                                  (x1 + wx2, y1 + wy2), (0, 0, 255), 2)
                    cv2.putText(annotated_frame, cls_name, (x1 + wx1, y1 + wy1 - 5),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

        # -----------------------------------------
        # TRIGGER ALERT (Only if weapon found)
        # -----------------------------------------
        now = time.time()
        if any(w in detected_weapons for w in ["gun", "knife"]):
            last = last_alert_times.get("weapon", 0)
            if now - last > WEAPON_ALERT_COOLDOWN:
                print("[Alert] Weapon found -> triggering communication_trigger")
                communication_trigger(weapon_detected=True)
                last_alert_times["weapon"] = now
            else:
                print("[Alert] Weapon found but cooldown active, skipping alert")

        # --- CSRNet async job ---
        if frame_count % CSRNET_INTERVAL == 0 and not csrnet_running:
            threading.Thread(target=run_csrnet, args=(frame.copy(), frame_count), daemon=True).start()

        # --- Save snapshot every N frames ---
        snapshot_path = None
        if frame_count % SNAPSHOT_INTERVAL == 0:
            snapshot_path = os.path.join(SNAPSHOT_FOLDER, f"frame_{frame_count}.jpg")
            cv2.imwrite(snapshot_path, frame)
            print(f"[Snapshot saved] {snapshot_path}")

        # --- Compose current count (prefer CSRNet if available, else YOLO) ---
        with lock:
            current_csr_count = csrnet_count
        # choose the more reliable/available count
        current_count = current_csr_count if current_csr_count and current_csr_count > 0 else yolo_people_count

        # -----------------------------------------
        # CROWD THRESHOLD ALERT
        # -----------------------------------------
        last = last_alert_times.get("crowd", 0)
        if current_count is not None and current_count > CROWD_THRESHOLD:
            if now - last > CROWD_ALERT_COOLDOWN:
                print(f"[Alert] Crowd threshold exceeded ({current_count} > {CROWD_THRESHOLD}) -> triggering communication_trigger")
                communication_trigger(crowd_count=int(current_count), threshold=CROWD_THRESHOLD)
                last_alert_times["crowd"] = now
            else:
                print("[Alert] Crowd threshold exceeded but cooldown active, skipping alert")

        # --- Save to MongoDB every frame ---
        with lock:
            doc = {
                "frame": frame_count,
                "timestamp": time.time(),
                "yolo_count": int(yolo_people_count),
                "csrnet_count": int(current_csr_count),
                "weapon_count": int(weapon_count),
                "weapon_types": weapon_types,
                "snapshot_path": snapshot_path  # None if not saved
            }
            try:
                collection.insert_one(doc)
            except Exception as e:
                print(f"[MongoDB Insert Error] {e}")

        # --- Overlay counts & annotations ---
        cv2.putText(annotated_frame, f"YOLO: {yolo_people_count}", (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
        cv2.putText(annotated_frame, f"CSRNet: {current_csr_count}", (20, 80),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
        cv2.putText(annotated_frame, f"Weapons: {weapon_count}", (20, 120),
                    cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 100, 255), 2)
        if snapshot_path:
            cv2.putText(annotated_frame, "Snapshot saved", (20, 160),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)

        # Display
        cv2.imshow("Crowd + Weapons + Snapshots", annotated_frame)

        frame_count += 1
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("Interrupted by user, exiting...")

finally:
    # -----------------------------
    # Cleanup
    # -----------------------------
    cap.release()
    cv2.destroyAllWindows()
    print("Clean exit.")
