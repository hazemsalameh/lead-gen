"""
SMS module: sends a text pitch to businesses using Twilio.
"""

import os
from twilio.rest import Client


def send_sms(phone: str, business_name: str, business_type: str) -> bool:
    """Send a short SMS pitch to the business phone number."""
    account_sid = os.environ.get("TWILIO_ACCOUNT_SID")
    auth_token = os.environ.get("TWILIO_AUTH_TOKEN")
    from_number = os.environ.get("TWILIO_PHONE_NUMBER")

    if not all([account_sid, auth_token, from_number]):
        print("  [!] Twilio credentials not set in .env")
        return False

    # Clean phone number — Twilio needs E.164 format
    cleaned = "".join(filter(str.isdigit, phone or ""))
    if len(cleaned) == 10:
        cleaned = f"+1{cleaned}"
    elif not cleaned.startswith("+"):
        cleaned = f"+{cleaned}"

    message = (
        f"Hi {business_name}! I was browsing {business_type}s and noticed you don't have a website. "
        f"I do web design on the side — I put together a free mockup for you. "
        f"Reply if you'd like me to send it over. — Hazem"
    )

    try:
        client = Client(account_sid, auth_token)
        client.messages.create(body=message, from_=from_number, to=cleaned)
        return True
    except Exception as e:
        print(f"  [!] SMS failed to {phone}: {e}")
        return False
