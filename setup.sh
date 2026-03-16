#!/bin/bash
set -e

echo "Setting up lead-gen..."

# Install Python deps
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium

# Create .env from example if not exists
if [ ! -f .env ]; then
  cp .env.example .env
  echo ".env created — fill in your API keys before running."
fi

echo ""
echo "Setup complete! Next steps:"
echo "  1. Edit .env with your API keys"
echo "  2. python main.py --niche 'restaurant' --city 'Toronto, ON' --dry-run"
