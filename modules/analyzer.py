"""
Analyzer module: scores existing websites and extracts contact emails.
Score breakdown:
  - No website at all: score = 0 (highest priority lead)
  - Has website but issues: 10–60 (good leads)
  - Modern, fast, mobile-friendly: 70–100 (skip or low priority)
"""

import re
import ssl
import socket
import time
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup


HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; LeadBot/1.0)"
}


def score_website(url: str) -> tuple[int, list[str]]:
    """
    Returns (score 0–100, list of issues found).
    Lower score = worse website = better lead.
    """
    if not url:
        return 0, ["No website listed"]

    issues = []
    score = 100

    try:
        start = time.time()
        resp = requests.get(url, headers=HEADERS, timeout=10, allow_redirects=True)
        load_time = time.time() - start
        html = resp.text
        soup = BeautifulSoup(html, "html.parser")
    except Exception as e:
        return 5, [f"Website unreachable: {e}"]

    # --- SSL ---
    parsed = urlparse(url)
    if parsed.scheme != "https":
        issues.append("No HTTPS")
        score -= 20
    else:
        try:
            ctx = ssl.create_default_context()
            with ctx.wrap_socket(socket.socket(), server_hostname=parsed.hostname):
                pass
        except Exception:
            issues.append("Invalid SSL certificate")
            score -= 15

    # --- Mobile viewport ---
    viewport = soup.find("meta", attrs={"name": "viewport"})
    if not viewport:
        issues.append("Not mobile-friendly (no viewport meta tag)")
        score -= 20

    # --- Load time ---
    if load_time > 4:
        issues.append(f"Slow load time ({load_time:.1f}s)")
        score -= 15
    elif load_time > 2:
        issues.append(f"Moderate load time ({load_time:.1f}s)")
        score -= 5

    # --- Copyright year (detect outdated) ---
    copyright_match = re.search(r"©\s*(\d{4})|copyright\s+(\d{4})", html, re.IGNORECASE)
    if copyright_match:
        year = int(copyright_match.group(1) or copyright_match.group(2))
        if year < 2020:
            issues.append(f"Outdated copyright year ({year})")
            score -= 15
        elif year < 2023:
            issues.append(f"Website may be outdated (copyright {year})")
            score -= 5

    # --- Basic design checks ---
    if not soup.find("nav") and not soup.find(attrs={"role": "navigation"}):
        issues.append("No navigation structure detected")
        score -= 5

    if not soup.find("img"):
        issues.append("No images found")
        score -= 5

    return max(0, score), issues


def extract_email(url: str, soup: BeautifulSoup = None) -> str | None:
    """Try to find a contact email from the website or its /contact page."""
    if not url:
        return None

    def find_in_html(html: str) -> str | None:
        matches = re.findall(
            r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", html
        )
        junk_domains = {"sentry.io", "example.com", "wixpress.com", "squarespace.com",
                        "booksy.com", "freeprivacypolicy.com", "eyebytes.com"}
        for m in matches:
            if any(m.endswith(ext) for ext in [".png", ".jpg", ".gif", ".svg"]):
                continue
            if m.split("@")[-1].lower() in junk_domains:
                continue
            return m
        return None

    try:
        resp = requests.get(url, headers=HEADERS, timeout=8)
        email = find_in_html(resp.text)
        if email:
            return email

        # Try /contact page
        base = url.rstrip("/")
        for path in ["/contact", "/contact-us", "/about"]:
            try:
                r = requests.get(base + path, headers=HEADERS, timeout=6)
                email = find_in_html(r.text)
                if email:
                    return email
            except Exception:
                continue
    except Exception:
        pass

    return None


def extract_email_from_social(business_name: str, phone: str = None) -> str | None:
    """Search for email via Instagram bio or Facebook page."""

    def find_in_html(html: str) -> str | None:
        matches = re.findall(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", html)
        skip = {".png", ".jpg", ".gif", ".svg", ".webp"}
        junk_domains = {"sentry.io", "example.com", "wixpress.com", "squarespace.com",
                        "booksy.com", "freeprivacypolicy.com"}
        for m in matches:
            if any(m.endswith(e) for e in skip):
                continue
            domain = m.split("@")[-1].lower()
            if domain in junk_domains:
                continue
            return m
        return None

    slug = re.sub(r"[^a-z0-9]", "", business_name.lower())

    # Try Instagram
    for ig_url in [
        f"https://www.instagram.com/{slug}/",
        f"https://www.instagram.com/{slug.replace(' ', '')}salon/",
    ]:
        try:
            r = requests.get(ig_url, headers={
                "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
            }, timeout=8)
            if r.status_code == 200:
                email = find_in_html(r.text)
                if email:
                    return email
        except Exception:
            pass

    # Try Facebook
    fb_url = f"https://www.facebook.com/{slug}/"
    try:
        r = requests.get(fb_url, headers=HEADERS, timeout=8)
        if r.status_code == 200:
            email = find_in_html(r.text)
            if email:
                return email
    except Exception:
        pass

    return None


def analyze(business) -> dict:
    """Full analysis: score + issues + email extraction."""
    score, issues = score_website(business.website)
    email = None

    # Try website first
    if business.website:
        email = extract_email(business.website)

    # Fall back to Instagram/Facebook
    if not email:
        email = extract_email_from_social(business.name, business.phone)

    business.email = email

    return {
        "score": score,
        "issues": issues,
        "has_email": email is not None,
    }
