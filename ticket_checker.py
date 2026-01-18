import asyncio
from bs4 import BeautifulSoup
from datetime import datetime
from browser_controller import BrowserController
from config import Config
import json
import re

class TicketChecker:
    def __init__(self):
        self.browser = None
        self.previous_state = {}
        
    async def initialize(self):
        self.browser = BrowserController()
        await self.browser.initialize()
        
    async def check_broadway_direct(self, show_name):
        try:
            search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            
            success = await self.browser.navigate_to_url(search_url)
            if not success:
                return None
                
            await self.browser.human_delay(2, 4)
            
            content = await self.browser.get_page_content()
            if not content:
                return None
                
            soup = BeautifulSoup(content, 'lxml')
            
            show_link = soup.find('a', href=re.compile(r'/show/'))
            if show_link:
                show_url = show_link.get('href')
                if not show_url.startswith('http'):
                    show_url = f"https://www.broadwaydirect.com{show_url}"
                    
                success = await self.browser.navigate_to_url(show_url)
                if not success:
                    return None
                    
                await self.browser.human_delay(3, 6)
                
                content = await self.browser.get_page_content()
                soup = BeautifulSoup(content, 'lxml')
            
            tickets_data = await self.parse_ticket_availability(soup, show_name)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            await self.browser.take_screenshot(f"{show_name}_{timestamp}.png")
            
            return tickets_data
            
        except Exception as e:
            print(f"Error checking {show_name}: {e}")
            return None
            
    async def parse_ticket_availability(self, soup, show_name):
        tickets_data = {
            'show': show_name,
            'timestamp': datetime.now().isoformat(),
            'sections': {},
            'available': False
        }
        
        try:
            buy_buttons = soup.find_all(['a', 'button'], text=re.compile(r'buy|ticket|select', re.I))
            if buy_buttons:
                tickets_data['available'] = True
                
            for section in Config.SECTIONS_TO_MONITOR:
                section_element = soup.find(text=re.compile(section, re.I))
                if section_element:
                    parent = section_element.find_parent()
                    
                    available_seats = parent.find_all(['div', 'span', 'td'], 
                                                     class_=re.compile(r'available|seat|open', re.I))
                    
                    tickets_data['sections'][section] = {
                        'found': True,
                        'seat_count': len(available_seats),
                        'has_availability': len(available_seats) > 0
                    }
                    
                    if len(available_seats) > 0:
                        tickets_data['available'] = True
                else:
                    tickets_data['sections'][section] = {
                        'found': False,
                        'seat_count': 0,
                        'has_availability': False
                    }
            
            price_elements = soup.find_all(text=re.compile(r'\$\d+'))
            if price_elements:
                tickets_data['prices_found'] = len(price_elements)
                tickets_data['available'] = True
                
        except Exception as e:
            print(f"Error parsing tickets: {e}")
            
        return tickets_data
        
    async def check_telecharge(self, show_name):
        try:
            search_url = f"https://www.telecharge.com/search?q={show_name.replace(' ', '+')}"
            
            success = await self.browser.navigate_to_url(search_url)
            if not success:
                return None
                
            await self.browser.human_delay(2, 4)
            
            content = await self.browser.get_page_content()
            if not content:
                return None
                
            soup = BeautifulSoup(content, 'lxml')
            
            show_link = soup.find('a', href=re.compile(r'/production/'))
            if show_link:
                show_url = show_link.get('href')
                if not show_url.startswith('http'):
                    show_url = f"https://www.telecharge.com{show_url}"
                    
                success = await self.browser.navigate_to_url(show_url)
                if not success:
                    return None
                    
                await self.browser.human_delay(3, 6)
                
                content = await self.browser.get_page_content()
                soup = BeautifulSoup(content, 'lxml')
            
            tickets_data = await self.parse_ticket_availability(soup, show_name)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            await self.browser.take_screenshot(f"{show_name}_telecharge_{timestamp}.png")
            
            return tickets_data
            
        except Exception as e:
            print(f"Error checking Telecharge {show_name}: {e}")
            return None
            
    def has_new_tickets(self, show_name, current_data):
        if show_name not in self.previous_state:
            self.previous_state[show_name] = current_data
            return False
            
        previous = self.previous_state[show_name]
        
        if not previous.get('available') and current_data.get('available'):
            self.previous_state[show_name] = current_data
            return True
            
        for section in Config.SECTIONS_TO_MONITOR:
            prev_section = previous.get('sections', {}).get(section, {})
            curr_section = current_data.get('sections', {}).get(section, {})
            
            if not prev_section.get('has_availability') and curr_section.get('has_availability'):
                self.previous_state[show_name] = current_data
                return True
                
            prev_count = prev_section.get('seat_count', 0)
            curr_count = curr_section.get('seat_count', 0)
            if curr_count > prev_count and curr_count > 0:
                self.previous_state[show_name] = current_data
                return True
        
        self.previous_state[show_name] = current_data
        return False
        
    async def close(self):
        if self.browser:
            await self.browser.close()
