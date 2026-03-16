#!/usr/bin/env python3
"""
lead-gen: Find local businesses with no/outdated websites,
generate a personalized sample site with Claude, and email them.

Usage:
  python main.py --niche "restaurant" --city "Toronto, ON" --limit 10
  python main.py --niche "plumber" --city "Hamilton, ON" --limit 5 --dry-run
  python main.py --niche "salon" --city "Mississauga, ON" --score-threshold 50
"""

import json
import os
import re
import time
from datetime import datetime
from pathlib import Path

import click
from dotenv import load_dotenv
from rich.console import Console
from rich.table import Table
from rich import print as rprint

from modules.discovery import find_businesses
from modules.analyzer import analyze
from modules.generator import generate_sample_website
from modules.screenshotter import screenshot_html
from modules.emailer import send_email
from modules.instagram_dm import find_instagram_handle, send_instagram_dm
from modules.sms import send_sms

load_dotenv()
console = Console()

OUTPUT_DIR = Path("output")
SAMPLES_DIR = OUTPUT_DIR / "samples"
LEADS_FILE = OUTPUT_DIR / "leads.json"

OUTPUT_DIR.mkdir(exist_ok=True)
SAMPLES_DIR.mkdir(exist_ok=True)


def load_leads() -> list:
    if LEADS_FILE.exists():
        return json.loads(LEADS_FILE.read_text())
    return []


def save_leads(leads: list):
    LEADS_FILE.write_text(json.dumps(leads, indent=2))


def already_contacted(place_id: str, leads: list) -> bool:
    return any(l["place_id"] == place_id for l in leads)


@click.command()
@click.option("--niche", required=True, help='Business type, e.g. "restaurant" or "plumber"')
@click.option("--city", required=True, help='City to search, e.g. "Toronto, ON"')
@click.option("--limit", default=10, show_default=True, help="Max businesses to process")
@click.option("--score-threshold", default=60, show_default=True,
              help="Only contact businesses with website score <= this (0=no website)")
@click.option("--dry-run", is_flag=True, help="Generate everything but don't send emails")
@click.option("--skip-generation", is_flag=True, help="Skip website generation (use existing samples)")
@click.option("--delay", default=30, show_default=True,
              help="Seconds to wait between emails (avoid spam flags)")
def run(niche, city, limit, score_threshold, dry_run, skip_generation, delay):
    """Find local businesses with weak/no websites and send them a sample + pitch."""

    _check_env()
    leads_db = load_leads()

    console.rule(f"[bold blue]Lead Gen: {niche} in {city}")

    # --- Step 1: Discover ---
    console.print(f"\n[cyan]Searching Google Places for '{niche}' in '{city}'...")
    businesses = find_businesses(niche, city, limit=limit * 2)  # fetch extra, filter down
    console.print(f"[green]Found {len(businesses)} businesses")

    # --- Step 2: Analyze & Filter ---
    qualified = []
    table = Table(title="Business Analysis", show_lines=True)
    table.add_column("Business", style="bold")
    table.add_column("Website", style="dim")
    table.add_column("Score", justify="center")
    table.add_column("Issues", style="yellow")
    table.add_column("Email", style="green")
    table.add_column("Status")

    for biz in businesses:
        if already_contacted(biz.place_id, leads_db):
            continue

        console.print(f"  Analyzing: [bold]{biz.name}[/bold]...", end=" ")
        result = analyze(biz)
        score = result["score"]
        issues = result["issues"]

        status = "[dim]skip[/dim]"
        if score <= score_threshold:
            if biz.email or not biz.website:
                qualified.append((biz, score, issues))
                status = "[green]✓ qualified[/green]"
            else:
                status = "[yellow]no email found[/yellow]"

        table.add_row(
            biz.name,
            biz.website or "[red]none[/red]",
            str(score),
            "\n".join(issues[:3]) if issues else "—",
            biz.email or "—",
            status,
        )
        console.print(f"score={score}")

        if len(qualified) >= limit:
            break

    console.print(table)
    console.print(f"\n[green]{len(qualified)} qualified leads found.")

    if not qualified:
        console.print("[yellow]No qualified leads. Try a different niche, city, or raise --score-threshold.")
        return

    # --- Step 3: Generate + Email ---
    sent = 0
    for i, (biz, score, issues) in enumerate(qualified):
        console.rule(f"[bold]{biz.name} ({i+1}/{len(qualified)})")

        sample_html_path = SAMPLES_DIR / f"{biz.place_id}.html"
        screenshot_path = str(SAMPLES_DIR / f"{biz.place_id}.png")

        # Generate sample website
        if not skip_generation or not sample_html_path.exists():
            console.print("  [cyan]Generating sample website with Claude...")
            biz._issues = issues  # pass issues for context
            html = generate_sample_website(biz)
            sample_html_path.write_text(html, encoding="utf-8")
            console.print(f"  [green]Sample saved: {sample_html_path}")
        else:
            html = sample_html_path.read_text(encoding="utf-8")
            console.print(f"  [dim]Using existing sample: {sample_html_path}")

        # Screenshot it
        if not Path(screenshot_path).exists() or not skip_generation:
            console.print("  [cyan]Taking screenshot...")
            screenshot_html(html, screenshot_path)
            console.print(f"  [green]Screenshot saved: {screenshot_path}")

        ref_code = _make_ref(biz.name, biz.place_id)
        biz_type = biz.types[0].replace("_", " ") if biz.types else "business"
        success = False
        channel = None

        # 1. Try email
        if biz.email:
            console.print(f"  [cyan]Sending email to: {biz.email}...")
            success = send_email(
                to_email=biz.email,
                business=biz,
                issues=issues,
                screenshot_path=screenshot_path,
                ref_code=ref_code,
                dry_run=dry_run,
            )
            channel = "email"

        # 2. Fall back to Instagram DM
        if not success:
            handle = find_instagram_handle(biz)
            if handle:
                console.print(f"  [cyan]Sending Instagram DM to: @{handle}...")
                if not dry_run:
                    success = send_instagram_dm(handle, biz.name, biz_type)
                else:
                    console.print(f"  [DRY RUN] Would DM @{handle}")
                    success = True
                channel = f"instagram:@{handle}"

        # 3. Fall back to SMS
        if not success and biz.phone:
            console.print(f"  [cyan]Sending SMS to: {biz.phone}...")
            if not dry_run:
                success = send_sms(biz.phone, biz.name, biz_type)
            else:
                console.print(f"  [DRY RUN] Would SMS {biz.phone}")
                success = True
            channel = f"sms:{biz.phone}"

        if success:
            console.print(f"  [green]✓ {'Queued' if dry_run else 'Sent'} via {channel}! [dim](Ref: {ref_code})")
            sent += 1
        elif not success and not biz.email and not biz.phone:
            console.print(f"  [yellow]No contact info found for {biz.name}, skipping.")

        _record_lead(leads_db, biz, score, issues, sent=success,
                     ref_code=ref_code,
                     html_path=str(sample_html_path),
                     screenshot_path=screenshot_path,
                     channel=channel)

        # Rate limiting
        if i < len(qualified) - 1 and not dry_run:
            console.print(f"  [dim]Waiting {delay}s before next email...")
            time.sleep(delay)

    save_leads(leads_db)
    console.rule("[bold green]Done")
    console.print(f"Processed: {len(qualified)} | Emails sent: {sent} | Leads logged: {LEADS_FILE}")


def _record_lead(leads_db, biz, score, issues, sent: bool,
                 ref_code="", html_path="", screenshot_path="", channel=""):
    leads_db.append({
        "ref_code": ref_code,
        "place_id": biz.place_id,
        "name": biz.name,
        "address": biz.address,
        "phone": biz.phone,
        "website": biz.website,
        "email": biz.email,
        "score": score,
        "issues": issues,
        "emailed": sent,
        "channel": channel,
        "sent_at": datetime.now().isoformat() if sent else None,
        "html_path": html_path,
        "screenshot_path": screenshot_path,
    })


def _make_ref(name: str, place_id: str) -> str:
    """e.g. 'CANOE-A3F2' — short code embedded in email subject for reply matching."""
    slug = re.sub(r"[^A-Z0-9]", "", name.upper())[:6]
    suffix = place_id[-4:].upper()
    return f"{slug}-{suffix}"


def _check_env():
    required = ["GOOGLE_PLACES_API_KEY", "ANTHROPIC_API_KEY", "GMAIL_ADDRESS"]
    missing = [k for k in required if not os.environ.get(k)]
    if missing:
        console.print(f"[red]Missing environment variables: {', '.join(missing)}")
        console.print("[yellow]Copy .env.example → .env and fill in your keys.")
        raise SystemExit(1)


if __name__ == "__main__":
    run()
