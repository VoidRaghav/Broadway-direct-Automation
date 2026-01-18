#!/usr/bin/env python3
"""
Broadway Direct Ticket Scraper - Direct URL Access
Goes straight to tickets page for reliable data extraction
"""

import sys
import json
import time
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup
import re
import os
import argparse

class DirectScraper:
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
    
    def find_series_id(self, show_name):
        """Find the series ID for a show by searching Broadway Direct"""
        try:
            show_slug = show_name.lower().replace(' ', '-').replace('the-', '')
            show_url = f"https://www.broadwaydirect.com/show/{show_slug}/"
            
            print(f"📍 Finding series ID from: {show_url}")
            self.driver.get(show_url)
            time.sleep(5)
            
            # Look for tickets URL in page source
            page_source = self.driver.page_source
            
            # Pattern: tickets.broadwaydirect.com/tickets/series/XXXXXX
            series_match = re.search(r'tickets\.broadwaydirect\.com/tickets/series/(\d+)', page_source)
            
            if series_match:
                series_id = series_match.group(1)
                print(f"✅ Found series ID: {series_id}\n")
                return series_id
            
            # Alternative: look in href attributes
            soup = BeautifulSoup(page_source, 'html.parser')
            ticket_links = soup.find_all('a', href=re.compile(r'/tickets/series/\d+'))
            
            if ticket_links:
                href = ticket_links[0].get('href')
                series_match = re.search(r'/tickets/series/(\d+)', href)
                if series_match:
                    series_id = series_match.group(1)
                    print(f"✅ Found series ID: {series_id}\n")
                    return series_id
            
            print("⚠️  Could not find series ID\n")
            return None
            
        except Exception as e:
            print(f"⚠️  Error finding series ID: {e}\n")
            return None
    
    def scrape_tickets_page(self, series_id):
        """Scrape data directly from tickets page"""
        try:
            tickets_url = f"https://tickets.broadwaydirect.com/tickets/series/{series_id}"
            
            print(f"📍 Loading tickets page: {tickets_url}")
            self.driver.get(tickets_url)
            
            # Wait for page to load completely
            print("⏳ Waiting for calendar to load...")
            time.sleep(15)  # Increased wait time
            
            # Try to wait for specific elements
            try:
                from selenium.webdriver.support.ui import WebDriverWait
                from selenium.webdriver.support import expected_conditions as EC
                
                # Wait for calendar or time buttons to appear
                WebDriverWait(self.driver, 20).until(
                    lambda d: len(d.find_elements(By.XPATH, "//button")) > 5 or
                              "PM" in d.page_source or "AM" in d.page_source
                )
                print("✅ Calendar elements detected")
            except:
                print("⚠️  Timeout waiting for calendar, proceeding anyway...")
            
            # Scroll to load all content
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(3)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(3)
            
            print("✅ Page loaded\n")
            
            # Check for iframes and switch if needed
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            if iframes:
                print(f"🔍 Found {len(iframes)} iframe(s), switching to first iframe...")
                self.driver.switch_to.frame(iframes[0])
                time.sleep(2)
            
            # Get page source for fallback parsing
            page_source = self.driver.page_source
            soup = BeautifulSoup(page_source, 'html.parser')
            
            # Extract data using JavaScript
            js_script = """
            const data = {
                dates_times: [],
                prices: [],
                sections: []
            };
            
            // Extract all time buttons with their dates
            const timeButtons = document.querySelectorAll('button');
            
            timeButtons.forEach(btn => {
                const text = btn.textContent || '';
                const timeMatch = text.match(/(\\d+:\\d+\\s*[AP]M)/i);
                
                if (timeMatch) {
                    // Find date in parent hierarchy
                    let elem = btn;
                    let foundDate = null;
                    
                    for (let i = 0; i < 15; i++) {
                        if (!elem.parentElement) break;
                        elem = elem.parentElement;
                        const parentText = elem.textContent || '';
                        const dateMatch = parentText.match(/(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\\s+(\\w+)\\s+(\\d+),\\s+(\\d{4})/i);
                        if (dateMatch) {
                            foundDate = dateMatch[0];
                            break;
                        }
                    }
                    
                    data.dates_times.push({
                        date: foundDate || 'Date not specified',
                        time: timeMatch[1],
                        available: !btn.disabled && !btn.classList.contains('disabled')
                    });
                }
            });
            
            // Extract prices from legend at top
            const priceElements = document.querySelectorAll('*');
            const seenPrices = new Set();
            
            priceElements.forEach(elem => {
                const text = elem.textContent || '';
                const priceMatches = text.matchAll(/\\$(\\d+\\.\\d+)/g);
                
                for (const match of priceMatches) {
                    const price = match[0];
                    const priceValue = parseFloat(match[1]);
                    
                    // Only prices that look like ticket prices (not totals, etc.)
                    if (priceValue >= 20 && priceValue <= 1000 && !seenPrices.has(price)) {
                        seenPrices.add(price);
                        data.prices.push(price);
                    }
                }
            });
            
            // Extract sections from seat map
            const allText = document.body.textContent || '';
            const sectionKeywords = ['ORCHESTRA', 'MEZZANINE', 'BALCONY'];
            
            // Look for exact section names in short text elements
            document.querySelectorAll('text, tspan, div, span').forEach(elem => {
                const text = (elem.textContent || '').trim().toUpperCase();
                
                if (text.length >= 5 && text.length <= 15) {
                    sectionKeywords.forEach(keyword => {
                        if (text === keyword && !data.sections.includes(keyword.toLowerCase())) {
                            data.sections.push(keyword.toLowerCase());
                        }
                    });
                }
            });
            
            return data;
            """
            
            extracted_data = self.driver.execute_script(js_script)
            
            # Fallback: Parse HTML directly if JavaScript found nothing
            if not extracted_data.get('dates_times') and not extracted_data.get('prices'):
                print("   JavaScript found no data, parsing HTML directly...")
                
                # Extract dates and times from HTML
                dates_times = []
                
                # Find all text containing times
                time_pattern = re.compile(r'(\d+:\d+\s*[AP]M)', re.I)
                date_pattern = re.compile(r'(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\s+(\w+)\s+(\d+),\s+(\d{4})', re.I)
                
                # Get all text from page
                all_text = soup.get_text()
                lines = all_text.split('\n')
                
                current_date = None
                for line in lines:
                    # Check for date
                    date_match = date_pattern.search(line)
                    if date_match:
                        current_date = date_match.group(0)
                    
                    # Check for times
                    time_matches = time_pattern.findall(line)
                    for time_val in time_matches:
                        dates_times.append({
                            'date': current_date if current_date else 'Date not specified',
                            'time': time_val,
                            'available': True
                        })
                
                extracted_data['dates_times'] = dates_times
                
                # Extract prices
                price_pattern = re.compile(r'\$(\d+\.?\d*)')
                prices = []
                seen_prices = set()
                
                for match in price_pattern.finditer(all_text):
                    price = match.group(0)
                    price_val = float(match.group(1))
                    
                    if 20 <= price_val <= 1000 and price not in seen_prices:
                        seen_prices.add(price)
                        prices.append(price)
                
                extracted_data['prices'] = list(prices)
                
                # Extract sections
                sections = []
                if 'ORCHESTRA' in all_text.upper():
                    sections.append('orchestra')
                if 'MEZZANINE' in all_text.upper():
                    sections.append('mezzanine')
                if 'BALCONY' in all_text.upper():
                    sections.append('balcony')
                
                extracted_data['sections'] = sections
            
            # Switch back from iframe if we switched
            if iframes:
                self.driver.switch_to.default_content()
            
            return extracted_data
            
        except Exception as e:
            print(f"❌ Error scraping tickets page: {e}")
            import traceback
            traceback.print_exc()
            return {'dates_times': [], 'prices': [], 'sections': []}
    
    def check_show(self, show_name, series_id=None, target_date=None, target_time=None):
        """Check availability for a show"""
        try:
            print(f"\n{'='*60}")
            print(f"🎭 Checking: {show_name}")
            if series_id:
                print(f"🎫 Series ID: {series_id}")
            if target_date:
                print(f"📅 Target Date: {target_date}")
            if target_time:
                print(f"🕐 Target Time: {target_time}")
            print(f"{'='*60}\n")
            
            # If no series ID provided, try to find it
            if not series_id:
                series_id = self.find_series_id(show_name)
                
                if not series_id:
                    return {
                        'show': show_name,
                        'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        'status': 'error',
                        'message': 'Could not find series ID for this show'
                    }
            
            # Scrape tickets page directly
            print("🔍 Extracting data from tickets page...\n")
            extracted_data = self.scrape_tickets_page(series_id)
            
            dates_times = extracted_data.get('dates_times', [])
            prices = extracted_data.get('prices', [])
            sections = extracted_data.get('sections', [])
            
            print(f"📅 Found {len(dates_times)} date/time slots")
            print(f"💰 Found {len(prices)} price levels")
            print(f"🎫 Found {len(sections)} sections")
            print()
            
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
            
            if has_available_dates:
                overall_status = 'available'
            elif has_dates:
                overall_status = 'likely_available'
            else:
                overall_status = 'unknown'
            
            # Build clean sections dict
            sections_dict = {section: 'available' for section in sections} if sections else {}
            
            # Build result
            result = {
                'show': show_name,
                'series_id': series_id,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'tickets_url': f"https://tickets.broadwaydirect.com/tickets/series/{series_id}",
                'status': overall_status,
                'dates_times': dates_times[:50] if dates_times else [],
                'total_slots': len(dates_times),
                'sections': sections_dict,
                'price_levels': sorted(list(set(prices)), key=lambda x: float(x.replace('$', '')), reverse=True)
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
                for section in sections:
                    print(f"      ✅ {section.title()}")
            
            if prices:
                print(f"\n   💰 Price Levels:")
                for price in prices:
                    print(f"      💵 {price}")
            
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
    parser = argparse.ArgumentParser(description='Broadway Direct Ticket Scraper - Direct URL Access')
    parser.add_argument('show', type=str, help='Show name to check')
    parser.add_argument('--series-id', type=str, help='Series ID (optional, will auto-detect if not provided)')
    parser.add_argument('--date', type=str, help='Filter by date')
    parser.add_argument('--time', type=str, help='Filter by time')
    
    args = parser.parse_args()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║    🎭 Broadway Direct Scraper - Direct Access 🎭         ║
║         Goes Straight to Tickets Page                     ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    scraper = DirectScraper()
    
    try:
        if not scraper.initialize_browser():
            return
        
        result = scraper.check_show(args.show, args.series_id, args.date, args.time)
        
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
        scraper.close()
        print("✅ Done\n")

if __name__ == "__main__":
    main()
