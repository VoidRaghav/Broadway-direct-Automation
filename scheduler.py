import asyncio
import random
from datetime import datetime
from config import Config

class SmartScheduler:
    def __init__(self, check_callback):
        self.check_callback = check_callback
        self.is_running = False
        
    def get_random_interval(self):
        interval = random.uniform(
            Config.CHECK_INTERVAL_MIN * 60,
            Config.CHECK_INTERVAL_MAX * 60
        )
        return interval
        
    async def start(self):
        self.is_running = True
        print(f"🤖 Scheduler started - checking every {Config.CHECK_INTERVAL_MIN}-{Config.CHECK_INTERVAL_MAX} minutes")
        
        while self.is_running:
            try:
                print(f"\n{'='*60}")
                print(f"⏰ Check cycle started at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"{'='*60}")
                
                await self.check_callback()
                
                interval = self.get_random_interval()
                minutes = interval / 60
                
                print(f"\n💤 Next check in {minutes:.1f} minutes")
                print(f"{'='*60}\n")
                
                await asyncio.sleep(interval)
                
            except KeyboardInterrupt:
                print("\n⚠️  Scheduler interrupted by user")
                self.is_running = False
                break
            except Exception as e:
                print(f"❌ Scheduler error: {e}")
                await asyncio.sleep(60)
                
    def stop(self):
        self.is_running = False
        print("🛑 Scheduler stopped")
