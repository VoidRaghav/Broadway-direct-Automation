#!/usr/bin/env python3
"""
Broadway Ticket Monitoring System
Approach: Hybrid DOM + Network Observation + Embedded Data
Tracks section-level availability changes (NOT per-seat)
"""

import sys
import json
import time
import re
import argparse
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from bs4 import BeautifulSoup
import os

class BroadwayMonitor:
    def __init__(self, headless=False):
        self.driver = None
        self.headless = headless
        self.state_db = {}  # Track previous states
        
    def initialize_browser(self):
        """Initialize Chrome with stealth settings"""
        try:
            chrome_options = Options()
            
            if self.headless:
                chrome_options.add_argument('--headless=new')
            
            chrome_options.add_argument('--disable-blink-features=AutomationControlled')
            chrome_options.add_argument('--window-size=1920,1080')
            chrome_options.add_argument('--start-maximized')
            chrome_options.add_argument('--no-sandbox')
            chrome_options.add_argument('--disable-dev-shm-usage')
            chrome_options.add_argument('--disable-gpu')
            chrome_options.add_argument('--remote-debugging-port=9222')
            # Force desktop user agent to avoid mobile redirects
            chrome_options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
            chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
            chrome_options.add_experimental_option('useAutomationExtension', False)
            
            # Prevent browser from closing
            chrome_options.add_experimental_option("detach", True)
            
            print("🌐 Launching browser...")
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(60)
            self.driver.implicitly_wait(15)
            
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            print("✅ Browser ready\n")
            return True
            
        except Exception as e:
            print(f"❌ Browser error: {e}")
            print("\n💡 Install Chrome: brew install --cask google-chrome")
            return False
    
    def ensure_browser_alive(self):
        """Check if browser is still alive, reinitialize if needed"""
        try:
            # Try to get current url to check if browser is alive
            _ = self.driver.current_url
            return True
        except:
            print("⚠️  Browser disconnected, reinitializing...")
            return self.initialize_browser()
    
    def detect_dom_signals(self, soup, page_source):
        """TIER 1: DOM-based signal detection"""
        signals = {
            'buy_buttons': [],
            'select_seats_links': [],
            'availability_text': [],
            'sold_out_markers': [],
            'section_indicators': []
        }
        
        # Buy/Ticket buttons
        buy_buttons = soup.find_all(['a', 'button'], string=re.compile(r'buy|ticket|select|purchase|book', re.I))
        for btn in buy_buttons:
            disabled = btn.get('disabled') or 'disabled' in btn.get('class', [])
            signals['buy_buttons'].append({
                'text': btn.get_text(strip=True),
                'enabled': not disabled,
                'href': btn.get('href', '')
            })
        
        # Select Seats links
        seat_links = soup.find_all('a', string=re.compile(r'select seats|choose seats', re.I))
        signals['select_seats_links'] = [link.get('href', '') for link in seat_links]
        
        # Availability text
        avail_text = soup.find_all(string=re.compile(r'available|tickets available|seats available', re.I))
        signals['availability_text'] = [text.strip() for text in avail_text if text.strip()]
        
        # Sold out markers
        sold_out = soup.find_all(string=re.compile(r'sold out|no tickets|unavailable', re.I))
        signals['sold_out_markers'] = [text.strip() for text in sold_out if text.strip()]
        
        # Section indicators
        for section in ['Orchestra', 'Mezzanine', 'Balcony', 'Front Mezzanine', 'Rear Mezzanine']:
            section_elements = soup.find_all(string=re.compile(section, re.I))
            if section_elements:
                signals['section_indicators'].append({
                    'section': section,
                    'mentions': len(section_elements)
                })
        
        return signals
    
    def extract_embedded_data(self, page_source):
        """TIER 2: Extract embedded JSON/data from page"""
        embedded = {
            'initial_state': None,
            'inline_json': [],
            'data_attributes': []
        }
        
        # Look for window.__INITIAL_STATE__ or similar
        state_pattern = r'window\.__INITIAL_STATE__\s*=\s*({.*?});'
        state_match = re.search(state_pattern, page_source, re.DOTALL)
        if state_match:
            try:
                embedded['initial_state'] = json.loads(state_match.group(1))
            except:
                pass
        
        # Look for inline JSON in script tags
        json_pattern = r'<script[^>]*>(.*?)</script>'
        for match in re.finditer(json_pattern, page_source, re.DOTALL):
            script_content = match.group(1)
            if 'availability' in script_content.lower() or 'ticket' in script_content.lower():
                embedded['inline_json'].append(script_content[:200])  # First 200 chars
        
        # Look for data-* attributes
        data_attrs = re.findall(r'data-available="([^"]*)"', page_source)
        embedded['data_attributes'] = data_attrs
        
        return embedded
    
    def parse_section_availability(self, signals, embedded):
        """Parse section-level availability from all signals"""
        sections = {}
        
        # Default sections
        section_names = ['Orchestra', 'Mezzanine', 'Balcony']
        
        for section_name in section_names:
            # Check if section is mentioned
            section_found = any(
                s['section'].lower() == section_name.lower() 
                for s in signals['section_indicators']
            )
            
            if not section_found:
                continue
            
            # Determine availability state
            state = 'unknown'
            
            # Check for sold out markers near section name
            if any(section_name.lower() in marker.lower() for marker in signals['sold_out_markers']):
                state = 'sold_out'
            # Check for availability indicators
            elif signals['buy_buttons'] and any(btn['enabled'] for btn in signals['buy_buttons']):
                state = 'available'
            elif signals['select_seats_links']:
                state = 'available'
            elif signals['availability_text']:
                state = 'available'
            # Check embedded data
            elif embedded['data_attributes']:
                if 'true' in embedded['data_attributes']:
                    state = 'available'
                elif 'false' in embedded['data_attributes']:
                    state = 'sold_out'
            
            sections[section_name.lower()] = state
        
        return sections
    
    def check_show(self, show_name):
        """Check availability for a show"""
        try:
            # Ensure browser is alive
            if not self.ensure_browser_alive():
                print("❌ Could not recover browser")
                return None
            
            print(f"\n{'='*60}")
            print(f"🔍 Monitoring: {show_name}")
            print(f"{'='*60}\n")
            
            # Navigate directly to search
            search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            print(f"📍 Searching for: {show_name}")
            
            try:
                self.driver.get(search_url)
                time.sleep(6)
            except Exception as e:
                print(f"⚠️  Page load issue: {e}")
                print("Continuing with current page state...")
            
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')
            
            print(f"✅ Page loaded: {self.driver.title}\n")
            
            # Try to find and navigate to show page
            show_links = soup.find_all('a', href=re.compile(r'/show/|/production/|/event/|hamilton|wicked'))
            
            # Also look for links with show names in text
            text_links = soup.find_all('a', string=re.compile(show_name, re.I))
            show_links.extend(text_links)
            
            if show_links:
                # Find the most relevant link
                for link in show_links[:5]:  # Check first 5 links
                    href = link.get('href', '')
                    if href and ('/show/' in href or '/production/' in href or show_name.lower() in href.lower()):
                        show_url = href
                        if not show_url.startswith('http'):
                            if show_url.startswith('//'):
                                show_url = f"https:{show_url}"
                            else:
                                show_url = f"https://www.broadwaydirect.com{show_url}"
                        
                        print(f"📍 Opening show page: {show_url}")
                        self.driver.get(show_url)
                        time.sleep(5)
                        
                        page_source = self.driver.page_source
                        soup = BeautifulSoup(page_source, 'lxml')
                        print(f"✅ Show page loaded: {self.driver.title}\n")
                        break
            else:
                print("⚠️  No show page found, analyzing search results\n")
            
            # TIER 1: DOM Signals
            print("🔍 Analyzing DOM signals...")
            dom_signals = self.detect_dom_signals(soup, page_source)
            
            # TIER 2: Embedded Data
            print("🔍 Extracting embedded data...")
            embedded_data = self.extract_embedded_data(page_source)
            
            # Parse section availability
            print("🔍 Parsing section availability...\n")
            sections = self.parse_section_availability(dom_signals, embedded_data)
            
            # Build simplified result for client
            result = {
                'show': show_name,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'url': self.driver.current_url,
                'sections': sections if sections else {'message': 'No section data available - may need to navigate to show page'},
                'status': 'available' if any(s == 'available' for s in sections.values()) else 'sold_out' if sections else 'unknown'
            }
            
            # Check for state change
            state_key = show_name.lower()
            if state_key in self.state_db:
                previous = self.state_db[state_key]
                if previous.get('sections') != result['sections']:
                    result['state_change'] = 'NEW_AVAILABILITY'
                    print("🚨 STATE CHANGE DETECTED!\n")
            
            # Update state
            self.state_db[state_key] = result
            
            # Display results
            print(f"📊 RESULTS:")
            print(f"   Status: {result['status'].upper()}")
            print(f"   Sections Detected: {len(sections)}")
            
            if sections:
                for section, status in sections.items():
                    emoji = "✅" if status == "available" else "❌" if status == "sold_out" else "❓"
                    print(f"      {emoji} {section.title()}: {status.upper()}")
            else:
                print(f"      ⚠️  No section data found - page may not have loaded properly")
            
            # Save screenshot
            os.makedirs('screenshots', exist_ok=True)
            screenshot_path = f"screenshots/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            self.driver.save_screenshot(screenshot_path)
            result['screenshot'] = screenshot_path
            print(f"\n📸 Screenshot: {screenshot_path}")
            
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
    parser = argparse.ArgumentParser(description='Broadway Ticket Monitoring System')
    parser.add_argument('--show', type=str, help='Show name to monitor')
    parser.add_argument('--once', action='store_true', help='Check once and exit')
    parser.add_argument('--monitor', action='store_true', help='Continuous monitoring')
    parser.add_argument('--interval', type=int, default=5, help='Check interval in minutes (default: 5)')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')
    
    args = parser.parse_args()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║      🎭 Broadway Ticket Monitoring System 🎭              ║
║         Hybrid DOM + Embedded Data Detection              ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    monitor = BroadwayMonitor(headless=args.headless)
    
    try:
        if not monitor.initialize_browser():
            return
        
        if args.show and args.once:
            # Single check mode
            result = monitor.check_show(args.show)
            if result:
                print(f"\n{'='*60}")
                print("📋 JSON OUTPUT:")
                print(f"{'='*60}")
                print(json.dumps(result, indent=2))
                print(f"{'='*60}\n")
                
                # Save result
                os.makedirs('results', exist_ok=True)
                json_file = f"results/{args.show.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(json_file, 'w') as f:
                    json.dump(result, f, indent=2)
                print(f"💾 Saved to: {json_file}\n")
        
        elif args.show and args.monitor:
            # Continuous monitoring mode
            print(f"🔄 Monitoring '{args.show}' every {args.interval} minutes")
            print("Press Ctrl+C to stop\n")
            
            while True:
                result = monitor.check_show(args.show)
                
                if result and result['state_change']['detected']:
                    print("\n🚨 ALERT: Availability changed!")
                    print(json.dumps(result['state_change'], indent=2))
                    
                    # Save alert
                    os.makedirs('alerts', exist_ok=True)
                    alert_file = f"alerts/{args.show.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                    with open(alert_file, 'w') as f:
                        json.dump(result, f, indent=2)
                    print(f"💾 Alert saved: {alert_file}")
                
                print(f"\n💤 Next check in {args.interval} minutes...")
                time.sleep(args.interval * 60)
        
        else:
            # Interactive mode
            print("📝 Interactive Mode - Enter show names to check")
            print("Type 'quit' to exit\n")
            
            while True:
                show_name = input("Enter show name: ").strip()
                
                if show_name.lower() in ['quit', 'exit', 'q']:
                    print("👋 Goodbye!")
                    break
                
                if not show_name:
                    continue
                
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
                    print(f"💾 Saved to: {json_file}\n")
    
    except KeyboardInterrupt:
        print("\n\n⚠️  Monitoring stopped by user")
    
    finally:
        monitor.close()
        print("✅ Browser closed\n")

if __name__ == "__main__":
    main()
