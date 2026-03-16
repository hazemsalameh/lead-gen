"""
Generator module: uses Claude API to generate a personalized sample website
for a business. Returns an HTML string with Tailwind CSS.
"""

import os
import anthropic


def generate_sample_website(business) -> str:
    """Generate a modern, personalized single-page HTML website sample."""
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    business_type = _simplify_types(business.types)
    issues_text = ""
    if hasattr(business, "_issues") and business._issues:
        issues_text = f"\nTheir current website issues: {', '.join(business._issues)}"

    prompt = f"""Create a complete, beautiful single-page HTML website for this local business:

Business Name: {business.name}
Type: {business_type}
Location: {business.address}
Phone: {business.phone or "Not listed"}
{issues_text}

Requirements:
- Use Tailwind CSS via CDN (https://cdn.tailwindcss.com)
- Modern, professional design with a color scheme fitting the business type
- Sections: Hero (with CTA), Services/Menu, About Us, Contact (with phone/address)
- Mobile responsive
- Smooth scroll navigation
- Use placeholder images from https://placehold.co/ (e.g. 800x400 for hero)
- Footer with copyright 2025
- NO JavaScript frameworks — vanilla JS only for any interactions
- The page should look like a REAL, polished website — not a template demo
- Add realistic placeholder content appropriate for a {business_type}

Return ONLY the complete HTML file content, nothing else."""

    with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=8000,
        thinking={"type": "adaptive"},
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        html = ""
        for text in stream.text_stream:
            html += text

    # Strip markdown fences if present
    html = html.strip()
    if html.startswith("```"):
        lines = html.split("\n")
        html = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

    return html


def _simplify_types(types: list) -> str:
    """Convert Google Places types to a human-readable business type."""
    priority = [
        "restaurant", "cafe", "bakery", "bar", "gym", "spa", "salon",
        "dentist", "doctor", "plumber", "electrician", "lawyer", "accountant",
        "real_estate_agency", "car_repair", "clothing_store", "hardware_store",
        "florist", "jewelry_store", "pet_store", "pharmacy",
    ]
    for t in priority:
        if t in types:
            return t.replace("_", " ").title()
    if types:
        return types[0].replace("_", " ").title()
    return "Local Business"
