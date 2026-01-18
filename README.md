


# Broadway Direct Automation

An automation and monitoring system for Broadway Direct ticket availability.

## Features
- Real-time ticket availability monitoring
- Seat map and show checks
- Notification-ready architecture
- Modular scrapers and checkers

## Tech Stack
- Python
- Playwright / Selenium
- Shell scripting

> Built for monitoring and alerting purposes.
======
# 🎭 Broadway Ticket Monitoring Bot

A smart, low-detection bot that monitors Broadway Direct and Telecharge for new ticket availability and sends instant alerts.

## 🎯 Features

- **Stealth Mode**: Behaves like a normal user to avoid detection
  - Random intervals between checks (3-7 minutes default)
  - Human-like delays and mouse movements
  - Real browser fingerprints
  - Session persistence
  
- **Multi-Platform Support**: 
  - Broadway Direct
  - Telecharge (ready to extend)
  
- **Smart Detection**: 
  - Tracks Orchestra and Mezzanine sections
  - Detects new ticket releases
  - Avoids duplicate alerts
  
- **Email Alerts**:
  - HTML formatted emails
  - Instant notifications
  - Console fallback

## 🚀 Quick Start

### 1. Installation

```bash
# Clone or navigate to the project
cd broadway-bot

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install chromium
```

### 2. Configuration

```bash
# Copy example config
cp .env.example .env

# Edit .env with your settings
nano .env
```

**Basic Configuration:**
```env
# Shows to monitor (comma-separated)
SHOWS_TO_MONITOR=Hamilton,Wicked,The Lion King

# Check interval (minutes)
CHECK_INTERVAL_MIN=3
CHECK_INTERVAL_MAX=7

# Browser mode
HEADLESS=true
```

**Email Configuration:**

For Gmail users:
1. Enable 2-factor authentication on your Google account
2. Generate an App Password: https://myaccount.google.com/apppasswords
3. Add to `.env`:
```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
EMAIL_FROM=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
EMAIL_TO=recipient@example.com
```

For other email providers:
- **Outlook/Hotmail**: `smtp.office365.com` port `587`
- **Yahoo**: `smtp.mail.yahoo.com` port `587`
- **Custom SMTP**: Use your provider's SMTP settings

### 3. Run the Bot

```bash
# Test notifications
python main.py test

# Single check (for testing)
python main.py check

# Start monitoring
python main.py monitor
```

## 📁 Project Structure

```
broadway-bot/
├── main.py                 # Main entry point
├── browser_controller.py   # Playwright automation with stealth
├── ticket_checker.py       # Ticket availability parser
├── notifier.py            # Email alert system
├── scheduler.py           # Smart random interval scheduler
├── config.py              # Configuration loader
├── requirements.txt       # Python dependencies
├── .env                   # Your configuration (create from .env.example)
└── README.md             # This file
```

## 🔧 How It Works

### Stealth Approach

The bot mimics normal user behavior:

1. **Random Timing**: Checks every 3-7 minutes (configurable) with random intervals
2. **Human Delays**: 2-5 second pauses between actions
3. **Mouse Movement**: Random cursor movements
4. **Scrolling**: Natural page scrolling
5. **Real Browser**: Uses actual Chromium with proper fingerprints
6. **Anti-Detection**: Removes webdriver flags and automation markers

### Detection Logic

1. Navigates to show page
2. Parses HTML for ticket availability
3. Checks Orchestra and Mezzanine sections
4. Compares with previous state
5. Alerts only on NEW tickets (no spam)
6. Takes screenshots for verification

## 🎮 Usage Examples

### Monitor Multiple Shows
```bash
# Edit .env
SHOWS_TO_MONITOR=Hamilton,Wicked,The Lion King,Book of Mormon

python main.py monitor
```

### Quick Test
```bash
# See the bot in action (non-headless)
# Edit .env: HEADLESS=false
python main.py check
```

### Test Alerts
```bash
python main.py test
```

## 📊 Output

The bot provides clear console output:

```
🔍 Checking Hamilton...
✅ Data retrieved for Hamilton
   Available: True
   Orchestra: 5 seats
   Mezzanine: 3 seats
🎉 NEW TICKETS DETECTED for Hamilton!
✅ Email notification sent

💤 Next check in 4.3 minutes
```

## 🛡️ Staying Under the Radar

**What the bot does:**
- ✅ Random intervals (not predictable)
- ✅ Human-like delays
- ✅ Real browser fingerprint
- ✅ Natural scrolling and mouse movement
- ✅ Proper headers and user agents
- ✅ Session persistence

**What to avoid:**
- ❌ Checking every 10 seconds (too aggressive)
- ❌ Running multiple instances on same IP
- ❌ Ignoring errors and hammering the site
- ❌ Using obvious automation patterns

**Best Practices:**
- Keep check intervals at 3+ minutes
- Monitor only shows you're interested in
- Use headless mode in production
- Review screenshots to verify detection works

## 🔍 Troubleshooting

### Bot not finding tickets
- Run with `HEADLESS=false` to see what's happening
- Check screenshots in `./screenshots/` folder
- Website structure may have changed (update selectors)

### No alerts received
- Run `python main.py test` to verify email setup
- Check SMTP settings and credentials in `.env`
- For Gmail, ensure you're using an App Password (not your regular password)
- Check spam/junk folder for test emails
- Alerts will print to console as fallback

### Browser errors
- Ensure Playwright is installed: `playwright install chromium`
- Check system resources (RAM, CPU)
- Try non-headless mode for debugging

## 📝 Customization

### Add More Shows
Edit `.env`:
```env
SHOWS_TO_MONITOR=Show1,Show2,Show3
```

### Change Check Frequency
Edit `.env`:
```env
CHECK_INTERVAL_MIN=5
CHECK_INTERVAL_MAX=10
```

### Monitor Different Sections
Edit `config.py`:
```python
SECTIONS_TO_MONITOR = ['Orchestra', 'Mezzanine', 'Balcony']
```

## 🚨 Important Notes

- This is for **personal use** to monitor ticket availability
- Respect the website's terms of service
- Don't run aggressively (use reasonable intervals)
- The bot behaves like a normal user checking manually
- Always comply with applicable laws and regulations

## 📄 License

This is a proof of concept for educational purposes.

## 🤝 Support

For issues or questions about the POC, review the code comments and configuration options.

---

**Built with:** Python, Playwright, BeautifulSoup
**Status:** Proof of Concept / Working Prototype
>>>>>>> e65ea53 (initial commit : broadway direct automation)
