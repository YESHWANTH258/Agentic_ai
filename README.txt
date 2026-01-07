================================================================================
AGENTIC AI CROWD MONITORING SYSTEM - SETUP AND USAGE GUIDE
================================================================================

This guide will help you:
1. Install dependencies and set up the environment
2. Train the weapon detection model using the provided dataset
3. Configure the system with your credentials
4. Run the complete agentic crowd monitoring system

================================================================================
PREREQUISITES
================================================================================

1. Python 3.8 or higher
2. MongoDB installed and running (default: localhost:27017)
3. CUDA-capable GPU (recommended for faster processing)
4. Twilio account with WhatsApp API access
5. Gmail account (optional, for email alerts)

================================================================================
STEP 1: INSTALL DEPENDENCIES
================================================================================

1. Create a virtual environment (recommended):
   python -m venv venv
   
2. Activate the virtual environment:
   Windows: venv\Scripts\activate
   Linux/Mac: source venv/bin/activate

3. Install required packages:
   pip install ultralytics opencv-python flask requests pandas pymongo python-dotenv transformers torch torchvision pillow twilio lwcc streamlit matplotlib seaborn

   OR install from requirements.txt if available:
   pip install -r requirements.txt

4. Install MongoDB:
   - Download from: https://www.mongodb.com/try/download/community
   - Install and start MongoDB service
   - Default connection: mongodb://localhost:27017/

================================================================================
STEP 2: UNDERSTAND THE DATASET STRUCTURE
================================================================================
Dowload Dataset at: https://www.kaggle.com/datasets/snehilsanyal/weapon-detection-test (OR)
get the suitable datasets from tusted providers such as kaggle etc.
The weapon detection dataset should be  located in the 'dataset' folder ,organise the folder to be in  the following structure:

dataset/
├── images/
│   ├── train/          ( training images)
│   ├── val/            (validation images)
│   └── test/           (test images)
├── labels/
│   ├── train/          (training label files in YOLO format)
│   └── val/            (validation label files in YOLO format)
└── weapons.yaml        (Dataset configuration file)

The dataset contains 6 weapon classes:
- Class 0: rifle
- Class 1: bazooka
- Class 2: hand_grenade
- Class 3: handgun
- Class 4: knife
- Class 5: sword

Each image has a corresponding .txt file in the labels folder with YOLO format annotations:
  class_id center_x center_y width height (normalized 0-1)

================================================================================
STEP 3: TRAIN THE WEAPON DETECTION MODEL
================================================================================

The system uses a custom-trained YOLO model for weapon detection. Follow these steps:

3.1 Verify Dataset Configuration:
   - Open 'weapons.yaml' in the root directory
   - Ensure the 'path' points to your dataset folder:
     path: ./dataset
   - Verify train/val paths are correct:
     train: images/train
     val: images/val

3.2 Train the Model:
   Open a Python terminal or create a training script and run:

   from ultralytics import YOLO
   
   # Load a pre-trained YOLO model (yolov8n.pt, yolov8m.pt, yolov8x.pt)
   # Smaller models train faster, larger models are more accurate
   model = YOLO('yolov8n.pt')  # or 'yolov8m.pt' or 'yolov8x.pt'
   
   # Train the model
   results = model.train(
       data='weapons.yaml',      # Path to dataset config
       epochs=100,               # Number of training epochs
       imgsz=640,                # Image size
       batch=16,                 # Batch size (adjust based on GPU memory)
       device='cuda',            # Use 'cpu' if no GPU available
       project='runs/detect',    # Project directory
       name='weapon_training',   # Training run name
       patience=50,              # Early stopping patience
       save=True,                # Save checkpoints
       plots=True                # Generate training plots
   )

   Alternative: Use command line:
   yolo detect train data=weapons.yaml model=yolov8n.pt epochs=100 imgsz=640 batch=16 device=cuda

3.3 Monitor Training:
   - Training progress will be displayed in the terminal
   - Checkpoints are saved in: runs/detect/weapon_training/weights/
   - Best model: runs/detect/weapon_training/weights/best.pt
   - Training plots: runs/detect/weapon_training/results.png

3.4 Validate the Model:
   After training, the model automatically validates on the validation set.
   Check the results in runs/detect/weapon_training/ for:
   - Precision, Recall, mAP metrics
   - Confusion matrix
   - Validation batch images with predictions

3.5 Note the Model Path:
   After training, note the path to your best.pt file. You'll need this in hugging.py:
   Example: runs/detect/weapon_training/weights/best.pt

================================================================================
STEP 4: CONFIGURE ENVIRONMENT VARIABLES
================================================================================

Create a .env file in the root directory with the following variables:

# Twilio WhatsApp Configuration
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_WHATSAPP_NUMBER=whatsapp:+14155238886
USER_WHATSAPP_NUMBER=whatsapp:+1234567890

# Gmail Configuration (Optional - for email alerts)
GMAIL_USER=your_email@gmail.com
GMAIL_PASS=your_app_password
TO_EMAIL=recipient@gmail.com

# MongoDB Configuration (if different from default)
MONGO_URI=mongodb://localhost:27017/

How to get Twilio credentials:
1. Sign up at https://www.twilio.com/
2. Get Account SID and Auth Token from dashboard
3. Enable WhatsApp Sandbox or get WhatsApp Business API access
4. Follow Twilio's WhatsApp setup guide

How to get Gmail App Password:
1. Enable 2-factor authentication on your Google account
2. Go to: https://myaccount.google.com/apppasswords
3. Generate an app password for "Mail"
4. Use this password in GMAIL_PASS (not your regular password)

================================================================================
STEP 5: CONFIGURE SYSTEM PARAMETERS
================================================================================

Edit the following files to match your setup:

5.1 hugging.py:
   - VIDEO_PATH: Path to your input video file
   - YOLO_PEOPLE_WEIGHTS: "yolov8x.pt" (will auto-download if not present)
   - YOLO_WEAPON_WEIGHTS: Path to your trained weapon model (best.pt)
   - CROWD_THRESHOLD: Alert threshold (default: 50 people)
   - CROWD_ALERT_COOLDOWN: Seconds between crowd alerts (default: 60)
   - WEAPON_ALERT_COOLDOWN: Seconds between weapon alerts (default: 30)

5.2 listener.py:
   - CROWD_THRESHOLD: Should match hugging.py threshold
   - POLL_INTERVAL: How often to check for alerts (default: 3 seconds)

5.3 communi.py:
   - Already configured to read from .env file
   - No changes needed if .env is set up correctly

================================================================================
STEP 6: RUN THE SYSTEM
================================================================================

6.1 Start MongoDB:
   Make sure MongoDB is running:
   Windows: Check Services or run: mongod
   Linux: sudo systemctl start mongod
   Mac: brew services start mongodb-community

6.2 Run the Main System:
   Option A - Using the orchestrator (recommended):
   python main.py
   
   This will start all agents:
   - Vision Agent (hugging.py)
   - Caption Agent (caption1.py)
   - Alert Listener (listener.py)
   - Optional Dashboard (csrnet_infer.py)

   Option B - Run agents individually:
   Terminal 1: python hugging.py
   Terminal 2: python caption1.py
   Terminal 3: python listener.py
   Terminal 4 (optional): python dashboard.py (for Streamlit) or python csrnet_infer.py (for Matplotlib)

6.3 Monitor the System:
   - Check terminal outputs for detection results
   - MongoDB will store all frame data in 'crowd_monitoring.frame_counts' collection
   - WhatsApp alerts will be sent when conditions are met
   - Snapshots are saved in 'snapshots/' folder

6.4 Stop the System:
   Press CTRL+C in the terminal running main.py
   Or stop individual agents with CTRL+C in their respective terminals

================================================================================
STEP 7: UNDERSTANDING THE SYSTEM COMPONENTS
================================================================================

7.1 Vision Processor Agent (hugging.py):
   - Processes video frames in real-time
   - Detects people using YOLOv8x
   - Counts dense crowds using CSRNet (async, every 10 frames)
   - Detects weapons using custom YOLO model (per-person crops)
   - Saves snapshots every 10 frames
   - Writes all data to MongoDB

7.2 Caption Generation Agent (caption1.py):
   - Polls MongoDB for new snapshots
   - Generates scene descriptions using BLIP model
   - Checks for suspicious keywords
   - Updates MongoDB with captions and alert flags

7.3 Alert Listener Agent (listener.py):
   - Polls MongoDB every 3 seconds
   - Checks for crowd surge (count > threshold)
   - Checks for weapon detection
   - Checks for suspicious captions
   - Triggers alerts via Communication Module

7.4 Communication Module (communi.py):
   - Formats alert messages
   - Sends WhatsApp alerts via Twilio
   - Sends email alerts via Gmail SMTP (optional)

7.5 Dashboard (dashboard.py or csrnet_infer.py):
   - Streamlit dashboard: Real-time visualization
   - Matplotlib dashboard: Animated analytics
   - Reads from MongoDB to display metrics

================================================================================
TROUBLESHOOTING
================================================================================

Issue: MongoDB connection error
Solution: Ensure MongoDB is running and accessible at mongodb://localhost:27017/

Issue: Model not found errors
Solution: 
- YOLOv8x.pt will auto-download on first use
- Ensure weapon model path in hugging.py points to your trained best.pt
- CSRNet uses pre-trained weights (SHA dataset)

Issue: WhatsApp alerts not sending
Solution:
- Verify Twilio credentials in .env file
- Check Twilio WhatsApp number format: whatsapp:+1234567890
- Ensure WhatsApp is enabled in your Twilio account
- Check Twilio console for error messages

Issue: CUDA out of memory
Solution:
- Reduce batch size in training
- Use smaller YOLO model (yolov8n instead of yolov8x)
- Process fewer frames simultaneously

Issue: Low detection accuracy
Solution:
- Train weapon model for more epochs
- Increase training dataset size
- Adjust confidence thresholds in hugging.py
- Fine-tune hyperparameters

Issue: System running slowly
Solution:
- Use GPU for inference (device='cuda')
- Reduce CSRNet processing frequency
- Reduce snapshot saving frequency
- Optimize MongoDB queries

================================================================================
DATASET INFORMATION
================================================================================

Training Set: 571 images
Validation Set: 143 images
Test Set: Available in dataset/images/test/

Classes: 6 weapon types (rifle, bazooka, hand_grenade, handgun, knife, sword)

Annotation Format: YOLO format (normalized coordinates)

To add more training data:
1. Add images to dataset/images/train/
2. Create corresponding .txt label files in dataset/labels/train/
3. Follow YOLO annotation format: class_id x_center y_center width height
4. Retrain the model

================================================================================
ADDITIONAL NOTES
================================================================================

- The system uses pre-trained models for person detection (YOLOv8x) and crowd counting (CSRNet)
- Only the weapon detection model needs to be trained on your dataset
- All agents communicate through MongoDB - no direct inter-agent communication
- The system is designed to be fault-tolerant: if one agent fails, others continue
- Configuration is centralized in .env file and individual agent scripts
- For production deployment, consider:
  * MongoDB replica sets for high availability
  * Multiple agent instances for scaling
  * Edge deployment with model quantization
  * Enhanced security for credentials

================================================================================
SUPPORT AND CONTACT
================================================================================

For issues or questions:
- Check MongoDB logs for database issues
- Check Twilio console for WhatsApp delivery status
- Review agent terminal outputs for error messages
- Verify all file paths and environment variables

================================================================================
END OF GUIDE
================================================================================

