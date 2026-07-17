import os
import requests
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

DEMO_MODE = False

# Twilio
TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM = os.getenv("TWILIO_PHONE_NUMBER")

# EmailJS
EMAILJS_SERVICE_ID = os.getenv("EMAILJS_SERVICE_ID")
EMAILJS_TEMPLATE_ID = os.getenv("EMAILJS_TEMPLATE_ID")
EMAILJS_PUBLIC_KEY = os.getenv("EMAILJS_PUBLIC_KEY")

def send_sms(to_number, message):
    if DEMO_MODE:
        print(f"📱 [DEMO] SMS To: {to_number} | {message}")
        return True

    if not all([TWILIO_SID, TWILIO_AUTH, TWILIO_FROM]):
        print("❌ Twilio credentials missing!")
        return False

    try:
        from twilio.rest import Client
        client = Client(TWILIO_SID, TWILIO_AUTH)
        msg = client.messages.create(
            body=message,
            from_=TWILIO_FROM,
            to=to_number
        )
        print(f"✅ SMS sent! SID: {msg.sid}")
        return True
    except Exception as e:
        print(f"❌ SMS failed: {e}")
        return False


def send_email(to_address, subject, body, severity="High"):
    if DEMO_MODE:
        print(f"📧 [DEMO] Email To: {to_address} | {subject}")
        return True

    if not all([EMAILJS_SERVICE_ID, EMAILJS_TEMPLATE_ID, EMAILJS_PUBLIC_KEY]):
        print("❌ EmailJS credentials missing!")
        return False

    try:
        # EmailJS REST API use kar rahe hain
        url = "https://api.emailjs.com/api/v1.0/email/send"

        payload = {
            "service_id": EMAILJS_SERVICE_ID,
            "template_id": EMAILJS_TEMPLATE_ID,
            "user_id": EMAILJS_PUBLIC_KEY,
            "template_params": {
                "to_email": to_address,
                "subject": subject,
                "message": body,
                "disaster_type": subject,
                "severity": severity,
                "time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            }
        }

        headers = {
            "Content-Type": "application/json",
            "origin": "http://localhost"
        }

        response = requests.post(url, json=payload, headers=headers)

        if response.status_code == 200:
            print(f"✅ Email sent via EmailJS to {to_address}!")
            return True
        else:
            print(f"❌ EmailJS failed: {response.status_code} - {response.text}")
            return False

    except Exception as e:
        print(f"❌ Email failed: {e}")
        return False