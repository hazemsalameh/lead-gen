"""Generate a creative SVG-based profile picture for Hazem Web Design."""

from playwright.sync_api import sync_playwright

HTML = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    width: 400px; height: 400px;
    background: #060810;
    display: flex; align-items: center; justify-content: center;
    overflow: hidden;
  }
</style>
</head>
<body>
<svg width="400" height="400" viewBox="0 0 400 400" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="cyan" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#00f5ff"/>
      <stop offset="100%" style="stop-color:#7b2ff7"/>
    </linearGradient>
    <linearGradient id="purple" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" style="stop-color:#7b2ff7"/>
      <stop offset="100%" style="stop-color:#00f5ff"/>
    </linearGradient>
    <radialGradient id="bg" cx="50%" cy="50%" r="50%">
      <stop offset="0%" style="stop-color:#0d0f2b"/>
      <stop offset="100%" style="stop-color:#060810"/>
    </radialGradient>
    <filter id="glow">
      <feGaussianBlur stdDeviation="4" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="bigglow">
      <feGaussianBlur stdDeviation="10" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <clipPath id="clip"><circle cx="200" cy="200" r="188"/></clipPath>
  </defs>

  <!-- Background -->
  <circle cx="200" cy="200" r="195" fill="url(#bg)"/>

  <!-- Rotating hex ring -->
  <polygon points="200,32 338,116 338,284 200,368 62,284 62,116"
    fill="none" stroke="url(#cyan)" stroke-width="1.2" opacity="0.18"/>
  <polygon points="200,55 318,127 318,273 200,345 82,273 82,127"
    fill="none" stroke="url(#purple)" stroke-width="0.7" opacity="0.12"/>

  <!-- Orbit circle -->
  <circle cx="200" cy="200" r="130" fill="none" stroke="#00f5ff" stroke-width="0.6"
    opacity="0.12" stroke-dasharray="3 7"/>

  <!-- Glow core -->
  <circle cx="200" cy="200" r="65" fill="#120830" opacity="0.9"/>
  <circle cx="200" cy="200" r="60" fill="none" stroke="url(#cyan)" stroke-width="1.5" opacity="0.4" filter="url(#glow)"/>

  <!-- Cursor icon — the web design symbol -->
  <!-- Arrow body -->
  <polygon points="178,158 178,242 196,224 210,258 222,253 208,219 230,219"
    fill="url(#cyan)" filter="url(#glow)" stroke="#060810" stroke-width="2" stroke-linejoin="round"/>

  <!-- Node dots on hexagon corners -->
  <circle cx="200" cy="32"  r="4" fill="#00f5ff" filter="url(#glow)" opacity="0.9"/>
  <circle cx="338" cy="116" r="4" fill="#7b2ff7" filter="url(#glow)" opacity="0.9"/>
  <circle cx="338" cy="284" r="4" fill="#00f5ff" filter="url(#glow)" opacity="0.7"/>
  <circle cx="200" cy="368" r="4" fill="#7b2ff7" filter="url(#glow)" opacity="0.7"/>
  <circle cx="62"  cy="284" r="4" fill="#00f5ff" filter="url(#glow)" opacity="0.7"/>
  <circle cx="62"  cy="116" r="4" fill="#7b2ff7" filter="url(#glow)" opacity="0.9"/>

  <!-- Connector lines from center to nodes (subtle) -->
  <line x1="200" y1="200" x2="200" y2="32"  stroke="#00f5ff" stroke-width="0.5" opacity="0.08"/>
  <line x1="200" y1="200" x2="338" y2="116" stroke="#7b2ff7" stroke-width="0.5" opacity="0.08"/>
  <line x1="200" y1="200" x2="62"  cy="116" stroke="#7b2ff7" stroke-width="0.5" opacity="0.08"/>

  <!-- Outer glow ring -->
  <circle cx="200" cy="200" r="190" fill="none" stroke="url(#cyan)" stroke-width="1" opacity="0.15"/>
</svg>
</body>
</html>"""

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 400, "height": 400})
    page.set_content(HTML)
    page.wait_for_timeout(500)
    page.screenshot(path="output/pfp.png", clip={"x": 0, "y": 0, "width": 400, "height": 400})
    browser.close()

print("PFP saved to output/pfp.png")
