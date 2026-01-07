import os
from PIL import Image
import torch
from transformers import BlipProcessor, BlipForConditionalGeneration
from pymongo import MongoClient

# -----------------------------
# MongoDB setup
# -----------------------------
client = MongoClient("mongodb://localhost:27017/")
db = client["crowd_monitoring"]
collection = db["frame_counts"]

# -----------------------------
# BLIP model setup
# -----------------------------
device = "cuda" if torch.cuda.is_available() else "cpu"
processor = BlipProcessor.from_pretrained("Salesforce/blip-image-captioning-base")
model = BlipForConditionalGeneration.from_pretrained("Salesforce/blip-image-captioning-base").to(device)

# -----------------------------
# Process snapshots
# -----------------------------
snapshot_docs = collection.find({"snapshot_path": {"$ne": None}, "scene_description": {"$exists": False}})

for doc in snapshot_docs:
    snapshot_path = doc["snapshot_path"]
    print(f"[Processing] {snapshot_path}")

    if not os.path.exists(snapshot_path):
        print(f"[Warning] Snapshot not found: {snapshot_path}")
        continue

    # Load and process image
    raw_image = Image.open(snapshot_path).convert("RGB")
    inputs = processor(raw_image, return_tensors="pt").to(device)

    # Generate caption
    out = model.generate(**inputs)
    caption = processor.decode(out[0], skip_special_tokens=True)
    print(f"[Caption] {caption}")

    # Update MongoDB
    collection.update_one(
        {"_id": doc["_id"]},
        {"$set": {"scene_description": caption}}
    )

print("✅ All snapshots processed with local BLIP.")
