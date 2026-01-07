import os
import smtplib
from email.mime.text import MIMEText
from twilio.rest import Client
from dotenv import load_dotenv
import time

load_dotenv()

# ---------------- TWILIO SETUP ----------------
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.getenv("TWILIO_WHATSAPP_NUMBER")
USER_WHATSAPP_NUMBER = os.getenv("USER_WHATSAPP_NUMBER")

twilio_client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# ---------------- GMAIL SETUP -----------------
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_PASS = os.getenv("GMAIL_PASS")
TO_EMAIL = os.getenv("TO_EMAIL")


# =====================================================================
# SEND WHATSAPP ALERT
# =====================================================================
def send_whatsapp_alert(message):
    try:
        msg = twilio_client.messages.create(
            body=message,
            from_=TWILIO_WHATSAPP_NUMBER,
            to=USER_WHATSAPP_NUMBER
        )
        print(f"[WhatsApp] Alert sent: {msg.sid}")
    except Exception as e:
        print(f"[WhatsApp ERROR] {e}")


# =====================================================================
# SEND EMAIL ALERT
# =====================================================================
def send_email_alert(subject, message):
    try:
        msg = MIMEText(message)
        msg["Subject"] = subject
        msg["From"] = GMAIL_USER
        msg["To"] = TO_EMAIL

        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(GMAIL_USER, GMAIL_PASS)
        server.sendmail(GMAIL_USER, TO_EMAIL, msg.as_string())
        server.quit()

        print("[Email] Alert sent")
    except Exception as e:
        print(f"[Email ERROR] {e}")


# =====================================================================
# SUSPICIOUS CAPTION CHECKER
# =====================================================================
def is_suspicious_caption(caption):
    """
    Returns True if caption contains suspicious keywords.
    Modify this list based on your project.
    """
    suspicious_keywords = [
        "fight", "violence", "weapon", "knife", "gun", "running",
        "chaos", "stampede", "panic", "injured", "blood", "danger"
    ]

    caption_lower = caption.lower()

    return any(word in caption_lower for word in suspicious_keywords)


# =====================================================================
# MAIN ALERT TRIGGER (ONLY YOUR 3 CONDITIONS)
# =====================================================================
def communication_trigger(crowd_count=None, threshold=None,
                          weapon_detected=False, caption=None):
    """
    Handles only:
    1. Crowd surge alerts
    2. Weapon detection alerts
    3. Suspicious caption alerts
    """

    # -----------------------------------------------------------
    # ALERT 1: CROWD EXCEEDS THRESHOLD
    # -----------------------------------------------------------
    if crowd_count is not None and threshold is not None:
        if crowd_count > threshold:
            msg = (f"🚨 CROWD SURGE DETECTED!\n"
                   f"Count: {crowd_count} (Threshold: {threshold})\n"
                   f"Time: {time.ctime()}")
            send_whatsapp_alert(msg)
            send_email_alert("Crowd Surge Detected", msg)
            print("[ALERT] Crowd surge alert sent.\n")

    # -----------------------------------------------------------
    # ALERT 2: WEAPON DETECTED
    # -----------------------------------------------------------
    if weapon_detected:
        msg = (f"⚠️ WEAPON DETECTED!\n"
               f"Time: {time.ctime()}")
        send_whatsapp_alert(msg)
        send_email_alert("Weapon Detected", msg)
        print("[ALERT] Weapon alert sent.\n")

    # -----------------------------------------------------------
    # ALERT 3: SUSPICIOUS CAPTION
    # -----------------------------------------------------------
    if caption:
        if is_suspicious_caption(caption):
            msg = (f"❗ SUSPICIOUS ACTIVITY DETECTED FROM CAPTION!\n"
                   f"Caption: {caption}\n"
                   f"Time: {time.ctime()}")
            send_whatsapp_alert(msg)
            send_email_alert("Suspicious Caption Alert", msg)
            print("[ALERT] Suspicious caption alert sent.\n")
