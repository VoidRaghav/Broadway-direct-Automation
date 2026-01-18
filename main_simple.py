import time
import sys
from simple_checker import SimpleTicketChecker
from notifier import Notifier
from config import Config

class SimpleBroadwayBot:
    def __init__(self):
        self.checker = SimpleTicketChecker()
        self.notifier = Notifier()
        
    def check_all_shows(self):
        for show in Config.SHOWS_TO_MONITOR:
            show = show.strip()
            
            ticket_data = self.checker.check_broadway_direct(show)
            
            if ticket_data:
                if self.checker.has_new_tickets(show, ticket_data):
                    print(f"\n🎉 NEW TICKETS DETECTED for {show}!")
                    self.notifier.send_alert(show, ticket_data, "Broadway Direct")
                else:
                    print(f"   No new tickets since last check\n")
            else:
                print(f"❌ Could not retrieve data for {show}\n")
                
            time.sleep(2)
            
    def run_single_check(self):
        self.check_all_shows()

def main():
    bot = SimpleBroadwayBot()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Monitoring Bot 🎭              ║
║              (Simple HTTP Version - POC)                   ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "test":
            print("🧪 Testing notification system...\n")
            notifier = Notifier()
            test_data = {
                'available': True,
                'sections': {
                    'Orchestra': {'has_availability': True, 'seat_count': 5},
                    'Mezzanine': {'has_availability': True, 'seat_count': 3}
                },
                'raw_data': {
                    'buy_buttons': 8,
                    'ticket_links': 12,
                    'price_elements': 15
                }
            }
            notifier.send_alert("Hamilton (TEST)", test_data, "Broadway Direct")
        elif command == "check":
            print("Running single check...\n")
            bot.run_single_check()
        else:
            print(f"Unknown command: {command}")
            print_usage()
    else:
        print("Running single check...\n")
        bot.run_single_check()

def print_usage():
    print("""
Usage:
    python main_simple.py [command]

Commands:
    check      - Run a single check (default)
    test       - Test notification system

Examples:
    python main_simple.py check
    python main_simple.py test
    """)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Bot shutdown complete")
