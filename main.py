import asyncio
import sys
from ticket_checker import TicketChecker
from notifier import Notifier
from scheduler import SmartScheduler
from config import Config

class BroadwayBot:
    def __init__(self):
        self.checker = None
        self.notifier = Notifier()
        self.scheduler = None
        
    async def check_all_shows(self):
        if not self.checker:
            self.checker = TicketChecker()
            await self.checker.initialize()
            
        for show in Config.SHOWS_TO_MONITOR:
            show = show.strip()
            print(f"\n🔍 Checking {show}...")
            
            ticket_data = await self.checker.check_broadway_direct(show)
            
            if ticket_data:
                print(f"✅ Data retrieved for {show}")
                print(f"   Available: {ticket_data.get('available', False)}")
                
                for section, data in ticket_data.get('sections', {}).items():
                    if data.get('has_availability'):
                        print(f"   {section}: {data.get('seat_count', 0)} seats")
                
                if self.checker.has_new_tickets(show, ticket_data):
                    print(f"🎉 NEW TICKETS DETECTED for {show}!")
                    self.notifier.send_alert(show, ticket_data, "Broadway Direct")
                else:
                    print(f"   No new tickets since last check")
            else:
                print(f"❌ Could not retrieve data for {show}")
                
            await asyncio.sleep(2)
            
    async def run_single_check(self):
        try:
            await self.check_all_shows()
        finally:
            if self.checker:
                await self.checker.close()
                
    async def run_continuous(self):
        try:
            self.scheduler = SmartScheduler(self.check_all_shows)
            await self.scheduler.start()
        except KeyboardInterrupt:
            print("\n⚠️  Bot stopped by user")
        finally:
            if self.checker:
                await self.checker.close()
                
    async def test_notifications(self):
        print("🧪 Testing notification system...")
        success = self.notifier.send_test_alert()
        if success:
            print("✅ Test notification sent successfully!")
        else:
            print("⚠️  No notification channels configured. Check .env file.")
            print("   Alerts will be printed to console.")

async def main():
    bot = BroadwayBot()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Monitoring Bot 🎭              ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "test":
            await bot.test_notifications()
        elif command == "check":
            print("Running single check...\n")
            await bot.run_single_check()
        elif command == "monitor":
            print("Starting continuous monitoring...\n")
            await bot.run_continuous()
        else:
            print(f"Unknown command: {command}")
            print_usage()
    else:
        print("Starting continuous monitoring...\n")
        await bot.run_continuous()

def print_usage():
    print("""
Usage:
    python main.py [command]

Commands:
    monitor    - Start continuous monitoring (default)
    check      - Run a single check and exit
    test       - Test notification system

Examples:
    python main.py monitor
    python main.py check
    python main.py test
    """)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n👋 Bot shutdown complete")
