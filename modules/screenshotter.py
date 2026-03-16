"""
Screenshotter module: renders the generated HTML sample using Playwright
and saves a screenshot PNG for embedding in the email.
"""

import os
import tempfile
from pathlib import Path


def screenshot_html(html: str, output_path: str) -> str:
    """
    Write HTML to a temp file, open in headless Chromium, take a screenshot.
    Returns the path to the saved PNG.
    """
    from playwright.sync_api import sync_playwright

    # Write HTML to a temp file
    with tempfile.NamedTemporaryFile(
        suffix=".html", delete=False, mode="w", encoding="utf-8"
    ) as f:
        f.write(html)
        tmp_path = f.name

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 900})
            page.goto(f"file://{tmp_path}", wait_until="networkidle", timeout=15000)

            # Full-page screenshot cropped to first 900px for email preview
            page.screenshot(
                path=output_path,
                clip={"x": 0, "y": 0, "width": 1280, "height": 900},
            )
            browser.close()
    finally:
        os.unlink(tmp_path)

    return output_path
