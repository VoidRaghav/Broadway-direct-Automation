import asyncio
import sys
import json
from datetime import datetime
from playwright.async_api import async_playwright
from bs4 import BeautifulSoup
import re

class RealtimeBroadwayChecker:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None
        
    async def initialize(self):
        """Initialize browser with stealth settings"""
        try:
            self.playwright = await async_playwright().start()
            
            self.browser = await self.playwright.chromium.launch(
                headless=False,
                args=[
                    '--disable-blink-features=AutomationControlled',
                    '--disable-features=IsolateOrigins,site-per-process',
                ]
            )
            
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                locale='en-US',
                timezone_id='America/New_York',
            )
            
            await self.context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                
                window.navigator.chrome = {
                    runtime: {}
                };
                
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """)
            
            self.page = await self.context.new_page()
            print("✅ Browser initialized successfully")
            
        except Exception as e:
            print(f"❌ Browser initialization error: {e}")
            raise
            
    async def check_show(self, show_name):
        """Check real-time availability for a specific show"""
        try:
            print(f"\n{'='*60}")
            print(f"🔍 Checking: {show_name}")
            print(f"{'='*60}")
            
            search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            print(f"📍 Navigating to: {search_url}")
            
            await self.page.goto(search_url, wait_until='networkidle', timeout=30000)
            await asyncio.sleep(3)
            
            content = await self.page.content()
            soup = BeautifulSoup(content, 'lxml')
            
            ticket_data = {
                'alert_type': 'TICKET_CHECK',
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'show': {
                    'name': show_name,
                    'platform': 'Broadway Direct',
                    'url': search_url
                },
                'availability': {
                    'has_tickets': False,
                    'sections': [],
                    'total_sections_available': 0,
                    'prices_found': 0
                },
                'raw_detection': {
                    'buy_buttons': 0,
                    'ticket_links': 0,
                    'price_elements': 0,
                    'show_links': 0
                },
                'metadata': {
                    'check_time': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'detection_method': 'playwright_browser',
                    'page_title': await self.page.title()
                }
            }
            
            show_links = soup.find_all('a', href=re.compile(r'/show/|/production/'))
            ticket_data['raw_detection']['show_links'] = len(show_links)
            
            if show_links:
                print(f"✅ Found {len(show_links)} show link(s)")
                show_link = show_links[0]
                show_url = show_link.get('href')
                
                if not show_url.startswith('http'):
                    show_url = f"https://www.broadwaydirect.com{show_url}"
                
                print(f"📍 Navigating to show page: {show_url}")
                ticket_data['show']['url'] = show_url
                
                await self.page.goto(show_url, wait_until='networkidle', timeout=30000)
                await asyncio.sleep(3)
                
                content = await self.page.content()
                soup = BeautifulSoup(content, 'lxml')
                ticket_data['metadata']['page_title'] = await self.page.title()
            
            buy_buttons = soup.find_all(['a', 'button'], text=re.compile(r'buy|ticket|select|get tickets|purchase', re.I))
            ticket_data['raw_detection']['buy_buttons'] = len(buy_buttons)
            
            ticket_links = soup.find_all('a', href=re.compile(r'ticket|buy|purchase', re.I))
            ticket_data['raw_detection']['ticket_links'] = len(ticket_links)
            
            price_elements = soup.find_all(text=re.compile(r'\$\d+'))
            ticket_data['raw_detection']['price_elements'] = len(price_elements)
            ticket_data['availability']['prices_found'] = len(price_elements)
            
            if buy_buttons or ticket_links or price_elements:
                ticket_data['availability']['has_tickets'] = True
            
            sections_found = {}
            for section_name in ['Orchestra', 'Mezzanine', 'Balcony', 'Front Mezzanine', 'Rear Mezzanine']:
                section_elements = soup.find_all(text=re.compile(section_name, re.I))
                if section_elements:
                    sections_found[section_name] = len(section_elements)
                    
                    parent_elements = []
                    for elem in section_elements[:3]:
                        parent = elem.find_parent()
                        if parent:
                            parent_elements.append(parent)
                    
                    available_indicators = 0
                    for parent in parent_elements:
                        if parent.find(text=re.compile(r'available|select|buy', re.I)):
                            available_indicators += 1
                    
                    ticket_data['availability']['sections'].append({
                        'section_name': section_name,
                        'found': True,
                        'mentions': len(section_elements),
                        'availability_indicators': available_indicators,
                        'likely_available': available_indicators > 0
                    })
            
            ticket_data['availability']['total_sections_available'] = len([s for s in ticket_data['availability']['sections'] if s.get('likely_available')])
            
            all_text = soup.get_text()
            keywords = ['sold out', 'no tickets', 'unavailable', 'coming soon']
            negative_indicators = sum(1 for keyword in keywords if keyword in all_text.lower())
            ticket_data['metadata']['negative_indicators'] = negative_indicators
            
            if negative_indicators > 2:
                ticket_data['availability']['has_tickets'] = False
            
            print(f"\n📊 Detection Results:")
            print(f"   Buy Buttons: {ticket_data['raw_detection']['buy_buttons']}")
            print(f"   Ticket Links: {ticket_data['raw_detection']['ticket_links']}")
            print(f"   Price Elements: {ticket_data['raw_detection']['price_elements']}")
            print(f"   Sections Found: {len(ticket_data['availability']['sections'])}")
            print(f"   Has Tickets: {ticket_data['availability']['has_tickets']}")
            
            screenshot_path = f"screenshots/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            await self.page.screenshot(path=screenshot_path, full_page=True)
            print(f"📸 Screenshot saved: {screenshot_path}")
            
            return ticket_data
            
        except Exception as e:
            print(f"❌ Error checking show: {e}")
            import traceback
            traceback.print_exc()
            return None
            
    async def close(self):
        """Close browser safely"""
        try:
            if self.page:
                await self.page.close()
        except:
            pass
        try:
            if self.context:
                await self.context.close()
        except:
            pass
        try:
            if self.browser:
                await self.browser.close()
        except:
            pass
        try:
            if self.playwright:
                await self.playwright.stop()
        except:
            pass

async def main():
    if len(sys.argv) < 2:
        print("""
╔════════════════════════════════════════════════════════════╗
║    🎭 Real-Time Broadway Ticket Availability Checker 🎭   ║
╚════════════════════════════════════════════════════════════╝

Usage: python realtime_checker.py "Show Name"

Examples:
  python realtime_checker.py "Hamilton"
  python realtime_checker.py "Wicked"
  python realtime_checker.py "The Lion King"
  python realtime_checker.py "Book of Mormon"

This will:
✓ Open a real browser (bypasses 403 errors)
✓ Navigate to Broadway Direct
✓ Search for the show
✓ Detect real-time ticket availability
✓ Return JSON with all details
✓ Save screenshot for verification
        """)
        return
    
    show_name = sys.argv[1]
    
    print("""
╔════════════════════════════════════════════════════════════╗
║    🎭 Real-Time Broadway Ticket Availability Checker 🎭   ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    checker = RealtimeBroadwayChecker()
    
    try:
        await checker.initialize()
        
        ticket_data = await checker.check_show(show_name)
        
        if ticket_data:
            print(f"\n{'='*60}")
            print("📋 JSON OUTPUT (for client demo):")
            print(f"{'='*60}")
            print(json.dumps(ticket_data, indent=2))
            print(f"{'='*60}\n")
            
            json_file = f"results/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            import os
            os.makedirs('results', exist_ok=True)
            with open(json_file, 'w') as f:
                json.dump(ticket_data, f, indent=2)
            print(f"💾 JSON saved to: {json_file}")
        
    finally:
        await checker.close()
        print("\n✅ Browser closed")

if __name__ == "__main__":
    asyncio.run(main())
