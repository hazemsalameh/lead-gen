"""
Instagram DM module: finds a business's Instagram handle and sends a DM
using Playwright browser automation.
"""

import os
import re
import time
import requests


HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LeadBot/1.0)"}


def find_instagram_handle(business) -> str | None:
    """Try to find Instagram handle from website URL or Google search."""
    # If their 'website' is actually an Instagram URL
    if business.website and "instagram.com" in business.website:
        match = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", business.website)
        if match:
            return match.group(1)

    # Try scraping their website for Instagram links
    if business.website:
        try:
            r = requests.get(business.website, headers=HEADERS, timeout=8)
            match = re.search(r"instagram\.com/([A-Za-z0-9_.]+)", r.text)
            if match and match.group(1) not in ("p", "reel", "explore", "accounts"):
                return match.group(1)
        except Exception:
            pass

    # Guess from business name
    slug = re.sub(r"[^a-z0-9]", "", business.name.lower())
    return slug if slug else None


def send_instagram_dm(handle: str, business_name: str, business_type: str) -> bool:
    """Log into Instagram and send a DM to the given handle."""
    from playwright.sync_api import sync_playwright

    ig_user = os.environ.get("INSTAGRAM_USERNAME")
    ig_pass = os.environ.get("INSTAGRAM_PASSWORD")

    if not ig_user or not ig_pass:
        print("  [!] INSTAGRAM_USERNAME or INSTAGRAM_PASSWORD not set in .env")
        return False

    message = (
        f"Hey {business_name}! I was looking up {business_type}s the other day and came across your page. "
        f"I noticed you don't have a website — I do web design on the side and put together a quick mockup "
        f"of what one could look like for you. Happy to send it over if you're interested, no pressure at all!"
    )

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            ctx = browser.new_context(
                user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) AppleWebKit/605.1.15"
            )
            page = ctx.new_page()

            # Login
            page.goto("https://www.instagram.com/accounts/login/", wait_until="networkidle")
            time.sleep(2)
            page.fill('input[name="username"]', ig_user)
            page.fill('input[name="password"]', ig_pass)
            page.click('button[type="submit"]')
            page.wait_for_timeout(4000)

            # Dismiss "Save login info" / notifications popups if present
            for btn_text in ["Not Now", "Not now"]:
                try:
                    page.get_by_role("button", name=btn_text).first.click(timeout=3000)
                    page.wait_for_timeout(1500)
                except Exception:
                    pass

            # Navigate to profile
            page.goto(f"https://www.instagram.com/{handle}/", wait_until="networkidle")
            time.sleep(2)

            # Check profile exists
            if "Page Not Found" in page.title() or "Sorry, this page" in page.content():
                print(f"  [!] Instagram profile not found: @{handle}")
                browser.close()
                return False

            # Click Message button
            try:
                page.get_by_role("button", name="Message").click(timeout=5000)
            except Exception:
                print(f"  [!] No Message button for @{handle} (private or no DMs)")
                browser.close()
                return False

            page.wait_for_timeout(2000)

            # Type and send message
            page.keyboard.type(message)
            page.wait_for_timeout(500)
            page.keyboard.press("Enter")
            page.wait_for_timeout(2000)

            browser.close()
            return True

    except Exception as e:
        print(f"  [!] Instagram DM failed for @{handle}: {e}")
        return False
