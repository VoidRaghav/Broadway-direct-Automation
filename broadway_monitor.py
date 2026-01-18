#!/usr/bin/env python3
"""
Broadway Ticket Monitor - Simplified & Robust
Uses direct URL navigation and better error handling
"""

import sys
import json
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re
import os

class BroadwayMonitor:
    def __init__(self):
        self.driver = None
        self.state_db = {}
        
    def initialize_browser(self):
        """Initialize Chrome"""
        try:
            chrome_options = Options()
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_argument('--start-maximized')
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            chrome_options.add_experimental_option("detach", True)
            chrome_options.page_load_strategy = 'eager'  # Don't wait for all resources
            
            print("🌐 Launching browser...")
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(30)
            
            print("✅ Browser ready\n")
            return True
            
        except Exception as e:
            print(f"❌ Browser error: {e}")
            return False
    
    def check_show(self, show_name):
        """Check availability for a show"""
        try:
            print(f"\n{'='*60}")
            print(f"🎭 Checking: {show_name}")
            print(f"{'='*60}\n")
            
            # Try direct show URL first (common pattern)
            show_slug = show_name.lower().replace(' ', '-').replace('the-', '')
            direct_urls = [
                f"https://www.broadwaydirect.com/show/{show_slug}/",
                f"https://www.telecharge.com/Broadway/{show_name.replace(' ', '-')}/",
            ]
            
            page_loaded = False
            final_url = ""
            
            for url in direct_urls:
                try:
                    print(f"📍 Trying: {url}")
                    self.driver.get(url)
                    time.sleep(5)
                    
                    # Check if page loaded successfully
                    if "404" not in self.driver.title and "Not Found" not in self.driver.title:
                        page_loaded = True
                        final_url = self.driver.current_url
                        print(f"✅ Loaded: {self.driver.title}\n")
                        break
                    else:
                        print(f"⚠️  Not found at this URL\n")
                except:
                    print(f"⚠️  Failed to load\n")
                    continue
            
            if not page_loaded:
                print("❌ Could not find show page")
                return {
                    'show': show_name,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'status': 'error',
                    'message': 'Show page not found - check show name spelling'
                }
            
            # Get page content
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')
            
            # Detect availability signals
            print("🔍 Analyzing page...\n")
            
            sections = {}
            
            # Look for section names and availability
            section_names = ['Orchestra', 'Mezzanine', 'Balcony', 'Front Mezzanine', 'Rear Mezzanine']
            
            for section in section_names:
                # Find section mentions
                section_text = soup.find_all(string=re.compile(section, re.I))
                
                if section_text:
                    # Check for availability indicators near section
                    status = 'unknown'
                    
                    for text in section_text[:3]:
                        parent = text.find_parent()
                        if parent:
                            parent_text = parent.get_text().lower()
                            
                            if any(word in parent_text for word in ['sold out', 'unavailable', 'no tickets']):
                                status = 'sold_out'
                                break
                            elif any(word in parent_text for word in ['available', 'select', 'buy', 'from $']):
                                status = 'available'
                                break
                    
                    sections[section.lower()] = status
            
            # Check for buy buttons
            buy_buttons = soup.find_all(['a', 'button'], string=re.compile(r'buy|ticket|select|purchase', re.I))
            has_buy_buttons = len(buy_buttons) > 0
            
            # Check for prices
            prices = soup.find_all(string=re.compile(r'\$\d+'))
            has_prices = len(prices) > 0
            
            # Determine overall status
            if sections:
                if any(s == 'available' for s in sections.values()):
                    overall_status = 'available'
                elif any(s == 'sold_out' for s in sections.values()):
                    overall_status = 'sold_out'
                else:
                    overall_status = 'unknown'
            elif has_buy_buttons and has_prices:
                overall_status = 'likely_available'
            else:
                overall_status = 'unknown'
            
            # Build result
            result = {
                'show': show_name,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'url': final_url,
                'status': overall_status,
                'sections': sections if sections else None
            }
            
            # Display results
            print(f"📊 RESULTS:")
            print(f"   Status: {overall_status.upper()}")
            
            if sections:
                print(f"   Sections:")
                for section, status in sections.items():
                    emoji = "✅" if status == "available" else "❌" if status == "sold_out" else "❓"
                    print(f"      {emoji} {section.title()}: {status.upper()}")
            else:
                print(f"   Sections: No section data detected")
                print(f"   Buy Buttons: {len(buy_buttons)}")
                print(f"   Prices Found: {len(prices)}")
            
            # Save screenshot
            os.makedirs('screenshots', exist_ok=True)
            screenshot_path = f"screenshots/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            self.driver.save_screenshot(screenshot_path)
            result['screenshot'] = screenshot_path
            print(f"\n📸 Screenshot: {screenshot_path}")
            
            # Check state change
            state_key = show_name.lower()
            if state_key in self.state_db:
                if self.state_db[state_key].get('sections') != result.get('sections'):
                    result['alert'] = 'AVAILABILITY_CHANGED'
                    print(f"\n🚨 ALERT: Availability changed!")
            
            self.state_db[state_key] = result
            
            return result
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()

def main():
    print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Monitor 🎭                     ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    if len(sys.argv) < 2:
        print("Usage: python broadway_monitor.py \"Show Name\"")
        print("\nExamples:")
        print("  python broadway_monitor.py \"Hamilton\"")
        print("  python broadway_monitor.py \"Wicked\"")
        print("  python broadway_monitor.py \"The Lion King\"")
        return
    
    show_name = sys.argv[1]
    
    monitor = BroadwayMonitor()
    
    try:
        if not monitor.initialize_browser():
            return
        
        result = monitor.check_show(show_name)
        
        if result:
            print(f"\n{'='*60}")
            print("📋 JSON OUTPUT:")
            print(f"{'='*60}")
            print(json.dumps(result, indent=2))
            print(f"{'='*60}\n")
            
            # Save result
            os.makedirs('results', exist_ok=True)
            json_file = f"results/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(json_file, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"💾 Saved: {json_file}\n")
    
    finally:
        monitor.close()
        print("✅ Done\n")

if __name__ == "__main__":
    main()
