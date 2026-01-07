
import cv2
import threading
import time
import os
from ultralytics import YOLO
from lwcc import LWCC
from pymongo import MongoClient

# -----------------------------
# MongoDB setup
# -----------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["crowd_monitoring"]
collection = db["frame_counts"]

# -----------------------------
# Models
# -----------------------------
yolo_people_model = YOLO("yolov8x.pt")  # Detect people
yolo_weapon_model = YOLO(r"C:\Users\yeshwanth\OneDrive\Desktop\PROJECTS\agentic_ai_crowd_system\runs\detect\train12\weights\best.pt")
CSRNET_MODEL_WEIGHTS = "SHA"

# -----------------------------
# Shared variables & locks
# -----------------------------
csrnet_count = 0
csrnet_running = False
lock = threading.Lock()
frame_count = 0

TEMP_PATH = "temp_frame.jpg"
SNAPSHOT_FOLDER = "snapshots"
os.makedirs(SNAPSHOT_FOLDER, exist_ok=True)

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
# Video input
# -----------------------------
video_path = r"C:\Users\yeshwanth\Downloads\crowd_videos\gun2.mp4"
cap = cv2.VideoCapture(video_path)
if not cap.isOpened():
    raise RuntimeError(f"Could not open video: {video_path}")

SNAPSHOT_INTERVAL = 10  # Save snapshot every N frames
CSRNET_INTERVAL = 10     # Run CSRNet every N frames

# -----------------------------
# Main loop
# -----------------------------
while True:
    ret, frame = cap.read()
    if not ret:
        break

    # --- YOLO people detection ---
    results = yolo_people_model(frame, conf=0.09)
    annotated_frame = results[0].plot()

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
    for (x1, y1, x2, y2) in person_boxes:
        crop = frame[y1:y2, x1:x2]
        if crop.size == 0:
            continue
        wres = yolo_weapon_model(crop, conf=0.01)
        if wres[0].boxes is not None:
            for wbox in wres[0].boxes:
                cls_idx = int(wbox.cls[0])
                cls_name = yolo_weapon_model.model.names[cls_idx]
                weapon_count += 1
                weapon_types[cls_name] = weapon_types.get(cls_name, 0) + 1

                # Draw weapon bounding box on main frame
                wx1, wy1, wx2, wy2 = map(int, wbox.xyxy[0])
                cv2.rectangle(annotated_frame, (x1 + wx1, y1 + wy1), (x1 + wx2, y1 + wy2), (0, 0, 255), 2)
                cv2.putText(annotated_frame, cls_name, (x1 + wx1, y1 + wy1 - 5),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 2)

    # --- CSRNet async ---
    if frame_count % CSRNET_INTERVAL == 0 and not csrnet_running:
        threading.Thread(target=run_csrnet, args=(frame.copy(), frame_count), daemon=True).start()

    # --- Save snapshot every N frames ---
    snapshot_path = None
    if frame_count % SNAPSHOT_INTERVAL == 0:
        snapshot_path = os.path.join(SNAPSHOT_FOLDER, f"frame_{frame_count}.jpg")
        cv2.imwrite(snapshot_path, frame)
        print(f"[Snapshot saved] {snapshot_path}")

    # --- Save to MongoDB every frame ---
    with lock:
        doc = {
            "frame": frame_count,
            "timestamp": time.time(),
            "yolo_count": int(yolo_people_count),
            "csrnet_count": int(csrnet_count),
            "weapon_count": int(weapon_count),
            "weapon_types": weapon_types,
            "snapshot_path": snapshot_path  # None if not saved
        }
        collection.insert_one(doc)

    # --- Overlay counts ---
    cv2.putText(annotated_frame, f"YOLO: {yolo_people_count}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 0, 0), 2)
    cv2.putText(annotated_frame, f"CSRNet: {csrnet_count}", (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
    cv2.putText(annotated_frame, f"Weapons: {weapon_count}", (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 100, 255), 2)
    if snapshot_path:
        cv2.putText(annotated_frame, "Snapshot saved", (20, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 2)

    cv2.imshow("Crowd + Weapons + Snapshots", annotated_frame)

    frame_count += 1
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# -----------------------------
# Cleanup
# -----------------------------
cap.release()
cv2.destroyAllWindows()
