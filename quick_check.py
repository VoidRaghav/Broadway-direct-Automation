#!/usr/bin/env python3
"""
Quick Broadway Ticket Checker - For Client Demo
Bypasses 403 errors using real browser automation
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

def check_broadway_show(show_name, headless=False):
    """
    Check real-time ticket availability for a Broadway show
    Returns JSON with all availability details
    """
    
    print(f"\n{'='*60}")
    print(f"🎭 Checking: {show_name}")
    print(f"{'='*60}\n")
    
    driver = None
    
    try:
        # Setup Chrome with anti-detection
        chrome_options = Options()
        
        if headless:
            chrome_options.add_argument('--headless=new')
        
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        print("🌐 Launching browser...")
        driver = webdriver.Chrome(options=chrome_options)
        
        # Remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        print("✅ Browser ready\n")
        
        # Navigate to Broadway Direct
        search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
        print(f"📍 Loading: {search_url}")
        
        driver.get(search_url)
        print("⏳ Waiting for page to load...")
        time.sleep(5)
        
        # Get page content
        page_source = driver.page_source
        soup = BeautifulSoup(page_source, 'lxml')
        
        print(f"✅ Page loaded: {driver.title}\n")
        
        # Initialize result data
        result = {
            'alert_type': 'REAL_TIME_CHECK',
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'show': {
                'name': show_name,
                'platform': 'Broadway Direct',
                'search_url': search_url,
                'current_url': driver.current_url
            },
            'page_info': {
                'title': driver.title,
                'loaded_successfully': True
            },
            'availability': {
                'has_tickets': False,
                'confidence': 'low',
                'sections': [],
                'total_sections_available': 0
            },
            'detection': {
                'buy_buttons': 0,
                'ticket_links': 0,
                'price_elements': 0,
                'show_links': 0
            }
        }
        
        # Look for show page links
        show_links = soup.find_all('a', href=re.compile(r'/show/|/production/|/event/'))
        result['detection']['show_links'] = len(show_links)
        
        if show_links:
            print(f"🔗 Found {len(show_links)} show link(s)")
            
            # Navigate to first show page
            show_url = show_links[0].get('href')
            if not show_url.startswith('http'):
                show_url = f"https://www.broadwaydirect.com{show_url}"
            
            print(f"📍 Opening show page: {show_url}")
            result['show']['show_page_url'] = show_url
            
            driver.get(show_url)
            print("⏳ Loading show details...")
            time.sleep(5)
            
            page_source = driver.page_source
            soup = BeautifulSoup(page_source, 'lxml')
            result['page_info']['title'] = driver.title
            result['show']['current_url'] = driver.current_url
            
            print(f"✅ Show page loaded: {driver.title}\n")
        
        # Detect ticket availability indicators
        print("🔍 Analyzing page content...\n")
        
        # Buy buttons
        buy_buttons = soup.find_all(['a', 'button'], text=re.compile(r'buy|ticket|select|get tickets|purchase|book now', re.I))
        result['detection']['buy_buttons'] = len(buy_buttons)
        print(f"   🎫 Buy buttons found: {len(buy_buttons)}")
        
        # Ticket links
        ticket_links = soup.find_all('a', href=re.compile(r'ticket|buy|purchase|checkout', re.I))
        result['detection']['ticket_links'] = len(ticket_links)
        print(f"   🔗 Ticket links found: {len(ticket_links)}")
        
        # Price elements
        price_elements = soup.find_all(text=re.compile(r'\$\d+'))
        result['detection']['price_elements'] = len(price_elements)
        print(f"   💰 Price elements found: {len(price_elements)}")
        
        # Check for sections
        print(f"\n   📍 Checking seating sections:")
        for section_name in ['Orchestra', 'Mezzanine', 'Balcony', 'Front Mezzanine', 'Rear Mezzanine']:
            section_mentions = soup.find_all(text=re.compile(section_name, re.I))
            if section_mentions:
                print(f"      ✓ {section_name}: {len(section_mentions)} mention(s)")
                
                # Check if section has availability indicators
                has_availability = False
                for mention in section_mentions[:3]:
                    parent = mention.find_parent()
                    if parent and parent.find(text=re.compile(r'available|select|buy|from \$', re.I)):
                        has_availability = True
                        break
                
                result['availability']['sections'].append({
                    'section_name': section_name,
                    'mentions': len(section_mentions),
                    'likely_available': has_availability
                })
        
        # Determine overall availability
        has_buy_elements = result['detection']['buy_buttons'] > 0 or result['detection']['ticket_links'] > 0
        has_prices = result['detection']['price_elements'] > 0
        has_sections = len(result['availability']['sections']) > 0
        
        # Check for negative indicators
        page_text = soup.get_text().lower()
        negative_keywords = ['sold out', 'no tickets available', 'currently unavailable']
        has_negative = any(keyword in page_text for keyword in negative_keywords)
        
        if has_buy_elements and has_prices and not has_negative:
            result['availability']['has_tickets'] = True
            result['availability']['confidence'] = 'high'
        elif has_buy_elements or has_prices:
            result['availability']['has_tickets'] = True
            result['availability']['confidence'] = 'medium'
        elif has_sections and not has_negative:
            result['availability']['has_tickets'] = True
            result['availability']['confidence'] = 'low'
        
        result['availability']['total_sections_available'] = len([s for s in result['availability']['sections'] if s.get('likely_available')])
        
        # Save screenshot
        os.makedirs('screenshots', exist_ok=True)
        screenshot_path = f"screenshots/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        driver.save_screenshot(screenshot_path)
        result['screenshot'] = screenshot_path
        
        print(f"\n📸 Screenshot saved: {screenshot_path}")
        
        # Summary
        print(f"\n{'='*60}")
        print(f"📊 RESULTS SUMMARY")
        print(f"{'='*60}")
        print(f"   Tickets Available: {result['availability']['has_tickets']}")
        print(f"   Confidence: {result['availability']['confidence']}")
        print(f"   Sections Found: {len(result['availability']['sections'])}")
        print(f"{'='*60}\n")
        
        return result
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        if driver:
            print("🔒 Closing browser...")
            driver.quit()
            print("✅ Done\n")

def main():
    if len(sys.argv) < 2:
        print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Quick Checker 🎭               ║
║              Real-Time Availability Check                  ║
╚════════════════════════════════════════════════════════════╝

Usage: python quick_check.py "Show Name"

Examples:
  python quick_check.py "Hamilton"
  python quick_check.py "Wicked"
  python quick_check.py "The Lion King"
  python quick_check.py "Book of Mormon"
  python quick_check.py "MJ The Musical"

This will:
✓ Bypass 403 errors using real Chrome browser
✓ Navigate to Broadway Direct
✓ Search for the show
✓ Detect real-time ticket availability
✓ Return detailed JSON output
✓ Save screenshot for verification

Perfect for client demos!
        """)
        return
    
    show_name = sys.argv[1]
    
    print("""
╔════════════════════════════════════════════════════════════╗
║         🎭 Broadway Ticket Quick Checker 🎭               ║
╚════════════════════════════════════════════════════════════╝
    """)
    
    result = check_broadway_show(show_name, headless=False)
    
    if result:
        print("="*60)
        print("📋 JSON OUTPUT (Copy this for client)")
        print("="*60)
        print(json.dumps(result, indent=2))
        print("="*60)
        
        # Save to file
        os.makedirs('results', exist_ok=True)
        json_file = f"results/{show_name.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(json_file, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"\n💾 JSON saved to: {json_file}")
        print("\n✅ Check complete! Show this output to your client.\n")

if __name__ == "__main__":
    main()
