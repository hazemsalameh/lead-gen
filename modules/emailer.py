"""
Emailer module: sends via Gmail API (OAuth) from hazemwebdesign@gmail.com.
"""

import os
import base64
import pickle
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from pathlib import Path

from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from jinja2 import Environment, FileSystemLoader


TEMPLATE_DIR = Path(__file__).parent / "templates"
CREDS_PATH = Path(__file__).parent.parent / "token.pickle"


def _get_gmail_service():
    with open(CREDS_PATH, "rb") as f:
        creds = pickle.load(f)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(CREDS_PATH, "wb") as f:
            pickle.dump(creds, f)
    return build("gmail", "v1", credentials=creds)


def render_email(business, issues: list[str], has_website: bool) -> str:
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)))
    template = env.get_template("email.html")
    return template.render(
        business_name=business.name,
        business_type=_business_type_label(business.types),
        city=_extract_city(business.address),
        has_website=has_website,
        issues=issues,
        sender_name=os.environ.get("YOUR_NAME", "Hazem"),
        sender_email=os.environ.get("GMAIL_ADDRESS", "hazemwebdesign@gmail.com"),
        sender_phone=os.environ.get("YOUR_PHONE", ""),
    )


def send_email(
    to_email: str,
    business,
    issues: list[str],
    screenshot_path: str,
    ref_code: str = "",
    dry_run: bool = False,
) -> bool:
    sender = os.environ.get("GMAIL_ADDRESS", "hazemwebdesign@gmail.com")
    subject = f"Quick idea for {business.name}'s online presence"
    html_body = render_email(business, issues, has_website=business.website is not None)

    msg = MIMEMultipart("related")
    msg["From"] = f"{os.environ.get('YOUR_NAME', 'Hazem')} <{sender}>"
    msg["To"] = to_email
    msg["Subject"] = subject

    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(html_body, "html"))
    msg.attach(alt)

    if Path(screenshot_path).exists():
        with open(screenshot_path, "rb") as f:
            img = MIMEImage(f.read())
            img.add_header("Content-ID", "<preview_image>")
            img.add_header("Content-Disposition", "inline", filename="preview.png")
            msg.attach(img)

    if dry_run:
        print(f"\n[DRY RUN] Would send to: {to_email} | Subject: {subject}")
        return True

    try:
        service = _get_gmail_service()
        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
        service.users().messages().send(userId="me", body={"raw": raw}).execute()
        return True
    except Exception as e:
        print(f"  [!] Email failed to {to_email}: {e}")
        return False


def _extract_city(address: str) -> str:
    """Extract just the city name from a full address, strip postal codes."""
    import re
    parts = [p.strip() for p in address.split(",")]
    # Remove parts that look like postal codes or provinces e.g. 'ON L6Y 0A1', 'Canada'
    clean = [p for p in parts if not re.search(r"\b[A-Z]{2}\b|\b[A-Z]\d[A-Z]\b|Canada", p)]
    # Return second-to-last clean part (city), or fallback
    if len(clean) >= 2:
        return clean[-2]
    elif clean:
        return clean[-1]
    return "your area"


def _business_type_label(types: list) -> str:
    priority = [
        "restaurant", "cafe", "bakery", "bar", "gym", "spa", "salon",
        "dentist", "doctor", "plumber", "electrician", "lawyer", "accountant",
    ]
    for t in priority:
        if t in types:
            return t
    return "local business"
