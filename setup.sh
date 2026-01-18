#!/bin/bash

echo "🎭 Broadway Ticket Bot - Setup Script"
echo "======================================"
echo ""

echo "📦 Creating virtual environment..."
python3 -m venv venv

echo "✅ Virtual environment created"
echo ""

echo "🔧 Activating virtual environment..."
source venv/bin/activate

echo "📥 Installing Python dependencies..."
pip install -r requirements.txt

echo "🌐 Installing Playwright browsers..."
playwright install chromium

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "1. Copy .env.example to .env: cp .env.example .env"
echo "2. Edit .env with your configuration"
echo "3. Run the bot: python main.py monitor"
echo ""
echo "To activate the virtual environment in the future:"
echo "  source venv/bin/activate"
