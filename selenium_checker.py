import sys
import json
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re
import os

class SeleniumBroadwayChecker:
    def __init__(self, headless=False):
        self.driver = None
        self.headless = headless
        
    def initialize(self):
        """Initialize Chrome with stealth settings"""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless=new')
            
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            self.driver = webdriver.Chrome(options=chrome_options)
            
            self.driver.execute_cdp_cmd('Network.setUserAgentOverride', {
                "userAgent": 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            })
            
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Browser initialized successfully")
            return True
            
        except Exception as e:
            print(f"❌ Browser initialization error: {e}")
            print("\n💡 Make sure Chrome/Chromium is installed:")
            print("   brew install --cask google-chrome")
            return False
            
    def check_show(self, show_name):
        """Check real-time availability for a specific show"""
        try:
            print(f"\n{'='*60}")
            print(f"🔍 Checking: {show_name}")
            print(f"{'='*60}")
            
            search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            print(f"📍 Navigating to: {search_url}")
            
            self.driver.get(search_url)
            time.sleep(4)
            
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')
            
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
                    'detection_method': 'selenium_chrome',
                    'page_title': self.driver.title,
                    'current_url': self.driver.current_url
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
                
                self.driver.get(show_url)
                time.sleep(4)
                
                page_source = self.driver.page_source
                soup = BeautifulSoup(page_source, 'lxml')
                ticket_data['metadata']['page_title'] = self.driver.title
                ticket_data['metadata']['current_url'] = self.driver.current_url
            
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
            print(f"   Page Title: {ticket_data['metadata']['page_title']}")
            print(f"   Current URL: {ticket_data['metadata']['current_url']}")
            print(f"   Buy Buttons: {ticket_data['raw_detection']['buy_buttons']}")
            print(f"   Ticket Links: {ticket_data['raw_detection']['ticket_links']}")
            print(f"   Price Elements: {ticket_data['raw_detection']['price_elements']}")
            print(f"   Sections Found: {len(ticket_data['availability']['sections'])}")
            print(f"   Has Tickets: {ticket_data['availability']['has_tickets']}")
            
            os.makedirs('screenshots', exist_ok=True)
            screenshot_path = f"screenshots/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            self.driver.save_screenshot(screenshot_path)
            print(f"📸 Screenshot saved: {screenshot_path}")
            
            return ticket_data
            
        except Exception as e:
            print(f"❌ Error checking show: {e}")
            import traceback
            traceback.print_exc()
            return None
            
    def close(self):
        """Close browser safely"""
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass

def main():
    if len(sys.argv) < 2:
        print("""
╔════════════════════════════════════════════════════════════╗
║    🎭 Real-Time Broadway Ticket Availability Checker 🎭   ║
╚════════════════════════════════════════════════════════════╝

Usage: python selenium_checker.py "Show Name"

Examples:
  python selenium_checker.py "Hamilton"
  python selenium_checker.py "Wicked"
  python selenium_checker.py "The Lion King"
  python selenium_checker.py "Book of Mormon"

This will:
✓ Open Chrome browser (bypasses 403 errors)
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
    
    checker = SeleniumBroadwayChecker(headless=False)
    
    try:
        if not checker.initialize():
            return
        
        ticket_data = checker.check_show(show_name)
        
        if ticket_data:
            print(f"\n{'='*60}")
            print("📋 JSON OUTPUT (for client demo):")
            print(f"{'='*60}")
            print(json.dumps(ticket_data, indent=2))
            print(f"{'='*60}\n")
            
            os.makedirs('results', exist_ok=True)
            json_file = f"results/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(json_file, 'w') as f:
                json.dump(ticket_data, f, indent=2)
            print(f"💾 JSON saved to: {json_file}")
        
    finally:
        checker.close()
        print("\n✅ Browser closed")

if __name__ == "__main__":
    main()
