#!/usr/bin/env python3
"""
Broadway Ticket Scraper - Complete & Accurate
Uses JavaScript execution for reliable data extraction
Works for ANY Broadway show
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

class BroadwayScraper:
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
    
    def extract_data_with_javascript(self):
        """Use JavaScript to extract all data from page"""
        
        # JavaScript to extract all dates, times, prices, and sections
        js_script = """
        const data = {
            dates_times: [],
            prices: [],
            sections: []
        };
        
        // Extract dates and times
        const timeButtons = document.querySelectorAll('button');
        const dateHeaders = document.querySelectorAll('*');
        
        let currentDate = null;
        
        dateHeaders.forEach(elem => {
            const text = elem.textContent || '';
            const dateMatch = text.match(/(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),\\s+(\\w+)\\s+(\\d+),\\s+(\\d{4})/i);
            if (dateMatch && text.length < 100) {
                currentDate = dateMatch[0];
            }
        });
        
        timeButtons.forEach(btn => {
            const text = btn.textContent || '';
            const timeMatch = text.match(/(\\d+:\\d+\\s*[AP]M)/i);
            
            if (timeMatch) {
                // Try to find date in parent hierarchy
                let elem = btn;
                let foundDate = null;
                
                for (let i = 0; i < 10; i++) {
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
                    date: foundDate || currentDate || 'Date not specified',
                    time: timeMatch[1],
                    available: !btn.disabled && !btn.classList.contains('disabled')
                });
            }
        });
        
        // Extract prices from page
        const allText = document.body.textContent || '';
        const priceMatches = allText.matchAll(/\\$(\\d+\\.?\\d*)/g);
        const seenPrices = new Set();
        
        for (const match of priceMatches) {
            const price = match[0];
            if (!seenPrices.has(price) && parseFloat(price.substring(1)) > 10) {
                seenPrices.add(price);
                data.prices.push(price);
            }
        }
        
        // Extract sections from SVG or text
        const sectionKeywords = ['ORCHESTRA', 'MEZZANINE', 'BALCONY'];
        const allElements = document.querySelectorAll('*');
        
        allElements.forEach(elem => {
            const text = (elem.textContent || '').trim().toUpperCase();
            
            if (text.length >= 5 && text.length <= 15) {
                sectionKeywords.forEach(keyword => {
                    if (text === keyword) {
                        if (!data.sections.includes(keyword.toLowerCase())) {
                            data.sections.push(keyword.toLowerCase());
                        }
                    }
                });
            }
        });
        
        return data;
        """
        
        try:
            result = self.driver.execute_script(js_script)
            return result
        except Exception as e:
            print(f"   ⚠️  JavaScript extraction error: {e}")
            return {'dates_times': [], 'prices': [], 'sections': []}
    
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
                    time.sleep(8)
                    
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
            
            print("🔍 Waiting for calendar to load...")
            
            # Wait longer for dynamic content to load
            time.sleep(10)
            
            # Scroll to ensure all content is loaded
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            self.driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(2)
            
            print("🔍 Extracting data using JavaScript...\n")
            
            # Extract all data using JavaScript
            extracted_data = self.extract_data_with_javascript()
            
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
            has_sections = len(sections) > 0
            has_prices = len(prices) > 0
            
            if has_available_dates:
                overall_status = 'available'
            elif has_dates or has_prices:
                overall_status = 'likely_available'
            else:
                overall_status = 'unknown'
            
            # Build clean sections dict
            sections_dict = {section: 'available' for section in sections} if sections else None
            
            # Build result
            result = {
                'show': show_name,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                'url': final_url,
                'status': overall_status,
                'dates_times': dates_times[:50] if dates_times else [],  # Limit to 50
                'total_slots': len(dates_times),
                'sections': sections_dict,
                'price_levels': sorted(list(set(prices)), key=lambda x: float(x.replace('$', '')), reverse=True)[:10]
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
                for price in prices[:10]:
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
    parser = argparse.ArgumentParser(description='Broadway Ticket Scraper - Complete Data Extraction')
    parser.add_argument('show', type=str, help='Show name to check')
    parser.add_argument('--date', type=str, help='Filter by date')
    parser.add_argument('--time', type=str, help='Filter by time')
    
    args = parser.parse_args()
    
    print("""
╔════════════════════════════════════════════════════════════╗
║       🎭 Broadway Ticket Scraper - Complete 🎭            ║
║         JavaScript-Powered Data Extraction                ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    scraper = BroadwayScraper()
    
    try:
        if not scraper.initialize_browser():
            return
        
        result = scraper.check_show(args.show, args.date, args.time)
        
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
