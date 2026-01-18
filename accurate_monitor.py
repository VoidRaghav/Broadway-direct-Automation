#!/usr/bin/env python3
"""
Broadway Ticket Monitor - Accurate & Complete Scraping
Extracts ALL data: dates, times, sections, prices
Works for ANY show without hardcoding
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

class AccurateMonitor:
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
            
            print("🌐 Launching browser...")
            self.driver = webdriver.Chrome(options=chrome_options)
            self.driver.set_page_load_timeout(45)
            
            print("✅ Browser ready\n")
            return True
            
        except Exception as e:
            print(f"❌ Browser error: {e}")
            return False
    
    def extract_all_dates_times(self):
        """Extract ALL dates and times using Selenium element detection"""
        dates_times = []
        
        try:
            # Wait for page to fully load and calendar to render
            print("   Waiting for calendar to load...")
            time.sleep(6)
            
            # Strategy 1: Find buttons with time text
            time_buttons = []
            
            # Try multiple selectors
            selectors = [
                "//button[contains(text(), ':')]",
                "//button[contains(text(), 'PM')]",
                "//button[contains(text(), 'AM')]",
                "//a[contains(text(), ':')]",
                "//*[contains(@class, 'time') or contains(@class, 'slot')]//button",
                "//button[contains(@aria-label, 'PM') or contains(@aria-label, 'AM')]"
            ]
            
            for selector in selectors:
                try:
                    buttons = self.driver.find_elements(By.XPATH, selector)
                    if buttons:
                        time_buttons.extend(buttons)
                        break
                except:
                    continue
            
            # Remove duplicates
            time_buttons = list(set(time_buttons))
            
            print(f"   Found {len(time_buttons)} time buttons")
            
            # If no buttons found, parse page source directly
            if not time_buttons:
                print("   No buttons found, parsing page source...")
                page_source = self.driver.page_source
                
                # Find all time patterns in page
                time_matches = re.finditer(r'(\d+:\d+\s*[AP]M)', page_source, re.I)
                times_found = set()
                
                for match in time_matches:
                    time_value = match.group(1)
                    if time_value not in times_found:
                        times_found.add(time_value)
                        
                        # Try to find associated date nearby
                        start_pos = max(0, match.start() - 500)
                        end_pos = min(len(page_source), match.end() + 500)
                        context = page_source[start_pos:end_pos]
                        
                        date_match = re.search(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\w+)\s+(\d+),\s+(\d{4})', context, re.I)
                        date_text = date_match.group(0) if date_match else 'Date not specified'
                        
                        dates_times.append({
                            'date': date_text,
                            'time': time_value,
                            'available': True  # Assume available if found in source
                        })
                
                return dates_times
            
            for time_btn in time_buttons:
                try:
                    time_text = time_btn.text.strip()
                    
                    # Extract time
                    time_match = re.search(r'(\d+:\d+\s*[AP]M)', time_text, re.I)
                    if not time_match:
                        continue
                    
                    time_value = time_match.group(1)
                    
                    # Find associated date by traversing up the DOM
                    current_elem = time_btn
                    date_text = None
                    
                    # Go up to 10 levels to find date
                    for _ in range(10):
                        try:
                            current_elem = current_elem.find_element(By.XPATH, "./..")
                            elem_text = current_elem.text
                            
                            # Look for date pattern
                            date_match = re.search(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\w+)\s+(\d+),\s+(\d{4})', elem_text, re.I)
                            if date_match:
                                date_text = date_match.group(0)
                                break
                        except:
                            break
                    
                    if not date_text:
                        # Try alternative: look for date in preceding sibling or nearby elements
                        try:
                            # Get all text from page and find dates near this time
                            page_text = self.driver.find_element(By.TAG_NAME, "body").text
                            lines = page_text.split('\n')
                            
                            # Find the line with our time
                            for i, line in enumerate(lines):
                                if time_value in line:
                                    # Look at previous lines for date
                                    for j in range(max(0, i-5), i):
                                        date_match = re.search(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\w+)\s+(\d+),\s+(\d{4})', lines[j], re.I)
                                        if date_match:
                                            date_text = date_match.group(0)
                                            break
                                    if date_text:
                                        break
                        except:
                            pass
                    
                    # Check if button is enabled/available
                    is_enabled = time_btn.is_enabled()
                    classes = time_btn.get_attribute('class') or ''
                    is_disabled = 'disabled' in classes.lower() or not is_enabled
                    
                    dates_times.append({
                        'date': date_text if date_text else 'Date not specified',
                        'time': time_value,
                        'available': not is_disabled
                    })
                    
                except Exception as e:
                    continue
            
        except Exception as e:
            print(f"   ⚠️  Date/time extraction error: {e}")
        
        return dates_times
    
    def extract_sections_from_seatmap(self, soup):
        """Extract Orchestra/Mezzanine sections from seat map"""
        sections = {}
        
        try:
            # Look for section labels - must be short and clean
            # Find text elements that are EXACTLY or nearly exactly these section names
            all_text = soup.find_all(string=True)
            
            for text in all_text:
                text_clean = text.strip()
                
                # Must be short (section labels are typically 5-15 characters)
                if len(text_clean) < 5 or len(text_clean) > 20:
                    continue
                
                # Check if it matches section names
                text_lower = text_clean.lower()
                
                if text_lower == 'orchestra' or text_lower == 'mezzanine' or text_lower == 'balcony':
                    # This is a clean section label
                    section_name = text_lower
                    
                    # Try to determine availability
                    parent = text.find_parent()
                    status = 'unknown'
                    
                    if parent:
                        # Check if this is part of the seat map SVG or visual representation
                        parent_name = parent.name if hasattr(parent, 'name') else ''
                        
                        # If it's in SVG or seat map context, it's likely a real section
                        if parent_name in ['text', 'tspan', 'g', 'svg', 'div']:
                            # Look for nearby seat indicators
                            # Check siblings or parent's children for seat availability
                            siblings = parent.find_next_siblings(limit=10) if hasattr(parent, 'find_next_siblings') else []
                            
                            for sibling in siblings:
                                sibling_text = sibling.get_text().lower() if hasattr(sibling, 'get_text') else ''
                                if 'available' in sibling_text or 'select' in sibling_text:
                                    status = 'available'
                                    break
                                elif 'sold' in sibling_text:
                                    status = 'sold_out'
                                    break
                            
                            sections[section_name] = status
        
        except Exception as e:
            print(f"   ⚠️  Section extraction error: {e}")
        
        return sections
    
    def extract_all_price_levels(self, soup):
        """Extract ALL price levels from the page"""
        price_levels = []
        
        try:
            # Strategy 1: Find price indicators in the legend/key area
            # These are usually displayed at the top with colored dots
            price_pattern = re.compile(r'\$\d+\.?\d*')
            
            # Find all elements containing prices
            price_containers = soup.find_all(string=price_pattern)
            
            seen_prices = set()
            
            for price_text in price_containers:
                # Extract all prices from this text
                prices = price_pattern.findall(str(price_text))
                
                for price in prices:
                    if price not in seen_prices:
                        seen_prices.add(price)
                        
                        # Determine status based on context
                        parent = price_text.find_parent() if hasattr(price_text, 'find_parent') else None
                        status = 'available'  # Default to available for price legend items
                        
                        if parent:
                            parent_text = parent.get_text().lower() if hasattr(parent, 'get_text') else ''
                            
                            # Check for sold out indicators
                            if 'sold' in parent_text or 'unavailable' in parent_text:
                                status = 'sold_out'
                        
                        price_levels.append({
                            'price': price,
                            'status': status
                        })
            
            # Sort by price value
            price_levels.sort(key=lambda x: float(x['price'].replace('$', '')), reverse=True)
        
        except Exception as e:
            print(f"   ⚠️  Price extraction error: {e}")
        
        return price_levels
    
    def check_show(self, show_name, target_date=None, target_time=None):
        """Check availability for a show"""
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
                    time.sleep(8)  # Wait for page to fully load
                    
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
            
            print("🔍 Extracting all data...\n")
            
            # Extract dates and times using Selenium
            print("📅 Extracting dates and times...")
            dates_times = self.extract_all_dates_times()
            print(f"   Found {len(dates_times)} date/time slots\n")
            
            # Get page source for BeautifulSoup parsing
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Extract sections
            print("🎫 Extracting seating sections...")
            sections = self.extract_sections_from_seatmap(soup)
            if sections:
                print(f"   Found sections: {', '.join(sections.keys())}\n")
            else:
                print(f"   No sections detected\n")
            
            # Extract price levels
            print("💰 Extracting price levels...")
            price_levels = self.extract_all_price_levels(soup)
            print(f"   Found {len(price_levels)} price levels\n")
            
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
                print(f"   Filtered to {len(dates_times)} matching slots\n")
            
            # Determine overall status
            has_dates = len(dates_times) > 0
            has_available_dates = any(dt.get('available', False) for dt in dates_times)
            has_sections = len(sections) > 0
            has_prices = len(price_levels) > 0
            
            if has_available_dates:
                overall_status = 'available'
            elif has_dates or has_prices:
                overall_status = 'likely_available'
            else:
                overall_status = 'unknown'
            
            # Build result
            result = {
                'show': show_name,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'url': final_url,
                'status': overall_status,
                'dates_times': dates_times if dates_times else [],
                'total_slots': len(dates_times),
                'sections': sections if sections else {},
                'price_levels': price_levels if price_levels else []
            }
            
            # Display results
            print(f"📊 RESULTS:")
            print(f"   Status: {overall_status.upper()}")
            print(f"   Total Date/Time Slots: {len(dates_times)}")
            
            if dates_times:
                print(f"\n   📅 Available Dates/Times (showing first 10):")
                for dt in dates_times[:10]:
                    status_emoji = "✅" if dt.get('available') else "❌"
                    print(f"      {status_emoji} {dt['date']} at {dt['time']}")
            
            if sections:
                print(f"\n   🎫 Seating Sections:")
                for section, status in sections.items():
                    emoji = "✅" if status == "available" else "❌" if status == "sold_out" else "❓"
                    print(f"      {emoji} {section.title()}: {status.upper()}")
            
            if price_levels:
                print(f"\n   💰 Price Levels:")
                for pl in price_levels[:10]:
                    emoji = "✅" if pl['status'] == "available" else "❌" if pl['status'] == "sold_out" else "❓"
                    print(f"      {emoji} {pl['price']}")
            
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
    parser = argparse.ArgumentParser(description='Broadway Ticket Monitor - Accurate Complete Scraping')
    parser.add_argument('show', type=str, help='Show name to check')
    parser.add_argument('--date', type=str, help='Filter by date (e.g., "January 18")')
    parser.add_argument('--time', type=str, help='Filter by time (e.g., "7:30 PM")')
    
    args = parser.parse_args()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║    🎭 Broadway Ticket Monitor - Complete Scraping 🎭     ║
║         Extracts ALL Dates, Times, Sections, Prices       ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    monitor = AccurateMonitor()
    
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
