#!/usr/bin/env python3
"""
Broadway Ticket Monitor - Accurate Section & Date/Time Detection
Fixes false positives and adds date/time availability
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
import argparse

class TicketMonitor:
    def __init__(self):
        self.driver = None
        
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
            chrome_options.page_load_strategy = 'eager'
            
            print("🌐 Launching browser...")
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(30)
            
            print("✅ Browser ready\n")
            return True
            
        except Exception as e:
            print(f"❌ Browser error: {e}")
            return False
    
    def extract_dates_and_times(self, soup, page_source):
        """Extract available dates and times from the page"""
        dates_times = []
        
        # Strategy 1: Look for date headers and associated time buttons
        # Common pattern: Date header followed by time buttons
        date_headers = soup.find_all(string=re.compile(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+\w+\s+\d+,\s+\d{4}', re.I))
        
        for date_header in date_headers:
            date_text = date_header.strip()
            
            # Find the parent container
            parent = date_header.find_parent()
            if parent:
                # Look for time buttons within or after this date
                container = parent.find_parent()
                if container:
                    time_buttons = container.find_all(['button', 'a'], string=re.compile(r'\d+:\d+\s*[AP]M', re.I))
                    
                    for time_btn in time_buttons:
                        time_text = time_btn.get_text(strip=True)
                        time_match = re.search(r'(\d+:\d+\s*[AP]M)', time_text, re.I)
                        
                        if time_match:
                            is_available = 'disabled' not in time_btn.get('class', []) and \
                                          'sold' not in time_text.lower() and \
                                          time_btn.get('disabled') is None
                            
                            dates_times.append({
                                'date': date_text,
                                'time': time_match.group(1),
                                'available': is_available
                            })
        
        # Strategy 2: Look for all time buttons and try to associate with nearest date
        if not dates_times:
            all_time_buttons = soup.find_all(['button', 'a'], string=re.compile(r'\d+:\d+\s*[AP]M', re.I))
            
            for time_btn in all_time_buttons:
                time_text = time_btn.get_text(strip=True)
                time_match = re.search(r'(\d+:\d+\s*[AP]M)', time_text, re.I)
                
                if time_match:
                    # Try to find associated date
                    parent = time_btn.find_parent()
                    date_text = "Date not specified"
                    
                    # Look for date in parent hierarchy
                    for _ in range(5):  # Check up to 5 levels up
                        if parent:
                            parent_text = parent.get_text()
                            date_match = re.search(r'(\w+day),\s+(\w+)\s+(\d+),\s+(\d{4})', parent_text)
                            if date_match:
                                date_text = date_match.group(0)
                                break
                            parent = parent.find_parent()
                    
                    is_available = 'disabled' not in time_btn.get('class', []) and \
                                  'sold' not in time_text.lower() and \
                                  time_btn.get('disabled') is None
                    
                    dates_times.append({
                        'date': date_text,
                        'time': time_match.group(1),
                        'available': is_available
                    })
        
        # Strategy 3: Check page source for embedded JSON data
        # Look for performance data in script tags
        script_tags = soup.find_all('script', type='application/ld+json')
        for script in script_tags:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and 'startDate' in data:
                    dates_times.append({
                        'date': data.get('startDate', ''),
                        'time': data.get('doorTime', 'Time not specified'),
                        'available': True
                    })
            except:
                pass
        
        # Strategy 4: Look for calendar/date picker elements
        calendar_dates = soup.find_all(['div', 'button'], attrs={'data-date': True})
        for cal_date in calendar_dates:
            date_value = cal_date.get('data-date')
            if date_value:
                # Look for associated times
                time_elements = cal_date.find_all(string=re.compile(r'\d+:\d+\s*[AP]M', re.I))
                if time_elements:
                    for time_elem in time_elements:
                        dates_times.append({
                            'date': date_value,
                            'time': time_elem.strip(),
                            'available': 'disabled' not in cal_date.get('class', [])
                        })
        
        return dates_times
    
    def detect_price_levels(self, soup):
        """Detect actual price levels/sections from the seat map"""
        price_levels = {}
        
        # Look for price indicators with colors/values
        price_elements = soup.find_all(['div', 'span', 'button'], class_=re.compile(r'price|seat|level', re.I))
        
        for elem in price_elements:
            text = elem.get_text(strip=True)
            
            # Look for price patterns like "$213.50", "$173.50", etc.
            price_match = re.search(r'\$(\d+\.?\d*)', text)
            if price_match:
                price = price_match.group(0)
                
                # Check if this price level has available seats
                # Look for seat count or availability indicators
                parent_text = elem.find_parent().get_text() if elem.find_parent() else text
                
                # Check for sold out or unavailable markers
                is_available = True
                if any(word in parent_text.lower() for word in ['sold out', 'unavailable', 'no seats']):
                    is_available = False
                
                # Check for seat indicators (dots, numbers, etc.)
                has_seats = bool(re.search(r'\d+\s*seat|available|select', parent_text.lower()))
                
                if price not in price_levels:
                    price_levels[price] = {
                        'price': price,
                        'status': 'available' if is_available and has_seats else 'unknown'
                    }
        
        return price_levels
    
    def detect_actual_sections(self, soup, page_source):
        """Detect actual seating sections with high accuracy"""
        sections = {}
        
        # Strategy 1: Look for clickable seat groups
        seat_groups = soup.find_all(['g', 'path', 'circle'], attrs={'class': re.compile(r'seat|available', re.I)})
        
        # Count available seats by looking at SVG elements or seat indicators
        available_seats = len([s for s in seat_groups if 'available' in str(s.get('class', [])).lower()])
        
        # Strategy 2: Check for section selectors or filters
        section_filters = soup.find_all(['button', 'div'], string=re.compile(r'orchestra|mezzanine|balcony', re.I))
        
        for filter_elem in section_filters:
            section_name = filter_elem.get_text(strip=True).lower()
            
            # Only add if it's actually a section selector, not just a label
            if any(keyword in str(filter_elem.get('class', [])).lower() for keyword in ['filter', 'select', 'option', 'button']):
                # Check if this section has seats
                parent = filter_elem.find_parent()
                if parent:
                    # Look for seat count or availability near this section
                    nearby_text = parent.get_text().lower()
                    
                    if 'sold out' in nearby_text or 'unavailable' in nearby_text:
                        sections[section_name] = 'sold_out'
                    elif any(word in nearby_text for word in ['available', 'select', 'seats']):
                        sections[section_name] = 'available'
        
        # Strategy 3: Analyze the seat map structure
        # If we see colored dots/seats, those represent actual availability
        if available_seats > 0:
            # This show has available seats, but we need to determine sections accurately
            # For now, just indicate general availability
            pass
        
        return sections
    
    def check_show(self, show_name, target_date=None, target_time=None):
        """Check availability for a show with optional date/time filter"""
        try:
            print(f"\n{'='*60}")
            print(f"🎭 Checking: {show_name}")
            if target_date:
                print(f"📅 Target Date: {target_date}")
            if target_time:
                print(f"🕐 Target Time: {target_time}")
            print(f"{'='*60}\n")
            
            # Try direct show URLs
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
                    time.sleep(6)
                    
                    if "404" not in self.driver.title and "Not Found" not in self.driver.title:
                        page_loaded = True
                        final_url = self.driver.current_url
                        print(f"✅ Loaded: {self.driver.title}\n")
                        break
                    else:
                        print(f"⚠️  Not found\n")
                except:
                    print(f"⚠️  Failed\n")
                    continue
            
            if not page_loaded:
                return {
                    'show': show_name,
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'status': 'error',
                    'message': 'Show page not found'
                }
            
            # Get page content
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            print("🔍 Analyzing page...\n")
            
            # Extract dates and times
            print("📅 Extracting available dates and times...")
            dates_times = self.extract_dates_and_times(soup, page_source)
            
            # Filter by target date/time if specified
            if target_date or target_time:
                filtered_dates = []
                for dt in dates_times:
                    match = True
                    if target_date and target_date.lower() not in dt['date'].lower():
                        match = False
                    if target_time and target_time.lower() not in dt['time'].lower():
                        match = False
                    if match:
                        filtered_dates.append(dt)
                dates_times = filtered_dates
            
            print(f"   Found {len(dates_times)} available date/time slots\n")
            
            # Detect price levels
            print("💰 Detecting price levels...")
            price_levels = self.detect_price_levels(soup)
            print(f"   Found {len(price_levels)} price levels\n")
            
            # Detect actual sections (more accurate)
            print("🎫 Detecting seating sections...")
            sections = self.detect_actual_sections(soup, page_source)
            
            # Check for general availability indicators
            buy_buttons = soup.find_all(['a', 'button'], string=re.compile(r'buy|ticket|select|purchase', re.I))
            has_buy_buttons = len([b for b in buy_buttons if 'disabled' not in b.get('class', [])]) > 0
            
            # Check for seat availability
            seat_indicators = soup.find_all(['circle', 'path', 'rect'], attrs={'class': re.compile(r'seat|available', re.I)})
            available_seats = len([s for s in seat_indicators if 'available' in str(s.get('class', [])).lower()])
            
            # Determine overall status
            if dates_times and has_buy_buttons:
                overall_status = 'available'
            elif available_seats > 0:
                overall_status = 'available'
            elif price_levels:
                overall_status = 'available'
            else:
                overall_status = 'unknown'
            
            # Build result
            result = {
                'show': show_name,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'url': final_url,
                'status': overall_status,
                'available_dates_times': dates_times[:10] if dates_times else None,  # Limit to 10
                'total_date_time_slots': len(dates_times),
                'price_levels': price_levels if price_levels else None,
                'sections': sections if sections else None,
                'seat_count_estimate': available_seats if available_seats > 0 else None
            }
            
            # Display results
            print(f"📊 RESULTS:")
            print(f"   Status: {overall_status.upper()}")
            print(f"   Available Date/Time Slots: {len(dates_times)}")
            
            if dates_times:
                print(f"\n   📅 Upcoming Dates/Times (showing first 5):")
                for dt in dates_times[:5]:
                    status_emoji = "✅" if dt.get('available') else "❌"
                    print(f"      {status_emoji} {dt['date']} at {dt['time']}")
            
            if price_levels:
                print(f"\n   💰 Price Levels:")
                for price, info in list(price_levels.items())[:5]:
                    status_emoji = "✅" if info['status'] == 'available' else "❓"
                    print(f"      {status_emoji} {price}")
            
            if sections:
                print(f"\n   🎫 Sections:")
                for section, status in sections.items():
                    emoji = "✅" if status == "available" else "❌"
                    print(f"      {emoji} {section.title()}: {status.upper()}")
            
            if available_seats > 0:
                print(f"\n   💺 Estimated Available Seats: {available_seats}")
            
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
    parser = argparse.ArgumentParser(description='Broadway Ticket Monitor with Date/Time Support')
    parser.add_argument('show', type=str, help='Show name to check')
    parser.add_argument('--date', type=str, help='Target date (e.g., "January 18" or "Friday")')
    parser.add_argument('--time', type=str, help='Target time (e.g., "7:30 PM")')
    
    args = parser.parse_args()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║      🎭 Broadway Ticket Monitor - Enhanced 🎭             ║
║         Date/Time Filtering & Accurate Detection          ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    monitor = TicketMonitor()
    
    try:
        if not monitor.initialize_browser():
            return
        
        result = monitor.check_show(args.show, args.date, args.time)
        
        if result:
            print(f"\n{'='*60}")
            print("📋 JSON OUTPUT:")
            print(f"{'='*60}")
            print(json.dumps(result, indent=2))
            print(f"{'='*60}\n")
            
            # Save result
            os.makedirs('results', exist_ok=True)
            filename = f"{args.show.replace(' ', '_')}"
            if args.date:
                filename += f"_{args.date.replace(' ', '_')}"
            if args.time:
                filename += f"_{args.time.replace(' ', '_').replace(':', '')}"
            filename += f"_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            
            json_file = f"results/{filename}"
            with open(json_file, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"💾 Saved: {json_file}\n")
    
    finally:
        monitor.close()
        print("✅ Done\n")

if __name__ == "__main__":
    main()
