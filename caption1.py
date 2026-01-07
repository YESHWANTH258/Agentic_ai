import os
import time
from PIL import Image
import torch
from transformers import BlipProcessor, BlipForConditionalGeneration
from pymongo import MongoClient
from communi import communication_trigger

def captioning_agent(interval=5):
    """
    Continuously checks MongoDB for new snapshots without captions,
    generates BLIP captions, and updates MongoDB.
    """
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

    print("📝 Captioning agent started. Checking for new snapshots every", interval, "seconds.")

    while True:
        # Fetch snapshots that don't yet have a caption
        snapshot_docs = collection.find({
            "snapshot_path": {"$ne": None},
            "scene_description": {"$exists": False}
        })

        for doc in snapshot_docs:
            snapshot_path = doc["snapshot_path"]
            if not os.path.exists(snapshot_path):
                print(f"[Warning] Snapshot not found: {snapshot_path}")
                continue

            try:
                # Load and process image
                raw_image = Image.open(snapshot_path).convert("RGB")
                inputs = processor(raw_image, return_tensors="pt").to(device)

                # Generate caption
                out = model.generate(**inputs)
                caption = processor.decode(out[0], skip_special_tokens=True)
                print(f"[Caption] {caption} -> {snapshot_path}")

                # Update MongoDB
                # collection.update_one(
                #     {"_id": doc["_id"]},
                #     {"$set": {"scene_description": caption}}
                collection.update_one(
                {"_id": doc["_id"]},
                {
                    "$set": {
                    "scene_description": caption,
                    "caption_timestamp": time.time(),   # <-- REQUIRED
                    "caption_alerted": False            # <-- REQUIRED
                            }
                }
                )

                
            except Exception as e:
                print(f"[Caption Error] {snapshot_path}: {e}")

        time.sleep(interval)  # Wait before checking again

if __name__ == "__main__":
    captioning_agent(interval=5)
