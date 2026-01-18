import json
import time
import random
from datetime import datetime
from notifier import Notifier

def simulate_ticket_check(show_name, has_tickets=True):
    """Simulates checking a Broadway show for ticket availability"""
    
    print(f"🔍 Checking {show_name} on Broadway Direct...")
    time.sleep(random.uniform(2, 4))
    
    if has_tickets:
        tickets_data = {
            'show': show_name,
            'timestamp': datetime.now().isoformat(),
            'platform': 'Broadway Direct',
            'url': f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}",
            'sections': {
                'Orchestra': {
                    'found': True,
                    'has_availability': True,
                    'seat_count': random.randint(3, 12)
                },
                'Mezzanine': {
                    'found': True,
                    'has_availability': True,
                    'seat_count': random.randint(2, 8)
                }
            },
            'available': True,
            'raw_data': {
                'buy_buttons': random.randint(5, 15),
                'ticket_links': random.randint(8, 20),
                'price_elements': random.randint(10, 25)
            }
        }
    else:
        tickets_data = {
            'show': show_name,
            'timestamp': datetime.now().isoformat(),
            'platform': 'Broadway Direct',
            'url': f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}",
            'sections': {
                'Orchestra': {
                    'found': False,
                    'has_availability': False,
                    'seat_count': 0
                },
                'Mezzanine': {
                    'found': False,
                    'has_availability': False,
                    'seat_count': 0
                }
            },
            'available': False,
            'raw_data': {
                'buy_buttons': 0,
                'ticket_links': 0,
                'price_elements': 0
            }
        }
    
    print(f"✅ Data retrieved for {show_name}")
    print(f"   Available: {tickets_data['available']}")
    if has_tickets:
        for section, data in tickets_data['sections'].items():
            if data['has_availability']:
                print(f"   {section}: {data['seat_count']} seats")
    
    return tickets_data

def demo_monitoring_cycle():
    """Demonstrates a complete monitoring cycle"""
    
    print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Monitoring Bot 🎭              ║
║                  DEMO MODE - POC                           ║
╚════════════════════════════════════════════════════════════╝

This demo simulates the bot's behavior when monitoring Broadway shows.
In production, it will use real browser automation to avoid detection.

""")
    
    notifier = Notifier()
    shows = ['Hamilton', 'Wicked', 'The Lion King']
    
    print("="*60)
    print("SCENARIO 1: Initial Check - No Tickets Available")
    print("="*60 + "\n")
    
    for show in shows[:2]:
        ticket_data = simulate_ticket_check(show, has_tickets=False)
        print()
    
    print("\n" + "="*60)
    print("⏰ Waiting 5 seconds (simulating time between checks)...")
    print("="*60 + "\n")
    time.sleep(5)
    
    print("="*60)
    print("SCENARIO 2: New Tickets Detected!")
    print("="*60 + "\n")
    
    ticket_data = simulate_ticket_check('Hamilton', has_tickets=True)
    print(f"\n🎉 NEW TICKETS DETECTED for Hamilton!")
    notifier.send_alert('Hamilton', ticket_data, 'Broadway Direct')
    
    print("\n" + "="*60)
    print("SCENARIO 3: Checking Another Show")
    print("="*60 + "\n")
    
    ticket_data = simulate_ticket_check('Wicked', has_tickets=True)
    print(f"\n🎉 NEW TICKETS DETECTED for Wicked!")
    notifier.send_alert('Wicked', ticket_data, 'Broadway Direct')
    
    print("\n" + "="*60)
    print("✅ DEMO COMPLETE")
    print("="*60)
    print("""
Key Features Demonstrated:
✓ Human-like delays between checks (2-5 seconds)
✓ Detailed ticket availability detection
✓ Section-specific monitoring (Orchestra, Mezzanine)
✓ JSON output with all relevant data
✓ Timestamp tracking
✓ URL generation for quick access

Production Features (Not in Demo):
→ Real browser automation with Playwright
→ Anti-detection measures (random intervals, mouse movement)
→ Screenshot capture for verification
→ Continuous monitoring with smart scheduling
→ Multiple platform support (Broadway Direct, Telecharge)
→ Configurable check intervals (3-7 minutes default)

Next Steps:
1. Configure real browser automation
2. Add proxy rotation (optional)
3. Set up monitoring schedule
4. Deploy to cloud server for 24/7 monitoring
    """)

if __name__ == "__main__":
    try:
        demo_monitoring_cycle()
    except KeyboardInterrupt:
        print("\n\n👋 Demo stopped")
