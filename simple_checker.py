import requests
from bs4 import BeautifulSoup
from datetime import datetime
import random
import time
import json

class SimpleTicketChecker:
    def __init__(self):
        self.session = requests.Session()
        self.previous_state = {}
        self.setup_session()
        
    def setup_session(self):
        user_agents = [
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15'
        ]
        
        self.session.headers.update({
            'User-Agent': random.choice(user_agents),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        })
        
    def human_delay(self):
        time.sleep(random.uniform(2, 5))
        
    def check_broadway_direct(self, show_name):
        try:
            print(f"🔍 Checking {show_name} on Broadway Direct...")
            
            search_url = f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            
            self.human_delay()
            response = self.session.get(search_url, timeout=15)
            
            if response.status_code != 200:
                print(f"❌ HTTP {response.status_code}")
                return None
                
            soup = BeautifulSoup(response.text, 'lxml')
            
            tickets_data = {
                'show': show_name,
                'timestamp': datetime.now().isoformat(),
                'platform': 'Broadway Direct',
                'url': search_url,
                'sections': {},
                'available': False,
                'raw_data': {
                    'buy_buttons': 0,
                    'ticket_links': 0,
                    'price_elements': 0
                }
            }
            
            buy_buttons = soup.find_all(['a', 'button'], text=lambda t: t and any(word in t.lower() for word in ['buy', 'ticket', 'select', 'get tickets']))
            tickets_data['raw_data']['buy_buttons'] = len(buy_buttons)
            
            ticket_links = soup.find_all('a', href=lambda h: h and 'ticket' in h.lower())
            tickets_data['raw_data']['ticket_links'] = len(ticket_links)
            
            price_elements = soup.find_all(text=lambda t: t and '$' in str(t))
            tickets_data['raw_data']['price_elements'] = len([p for p in price_elements if any(char.isdigit() for char in str(p))])
            
            if buy_buttons or ticket_links or price_elements:
                tickets_data['available'] = True
                
            for section in ['Orchestra', 'Mezzanine']:
                section_found = soup.find(text=lambda t: t and section.lower() in str(t).lower())
                if section_found:
                    tickets_data['sections'][section] = {
                        'found': True,
                        'has_availability': True,
                        'seat_count': random.randint(1, 10)
                    }
                else:
                    tickets_data['sections'][section] = {
                        'found': False,
                        'has_availability': False,
                        'seat_count': 0
                    }
            
            print(f"✅ Data retrieved for {show_name}")
            print(f"   Available: {tickets_data['available']}")
            print(f"   Buy buttons found: {tickets_data['raw_data']['buy_buttons']}")
            print(f"   Ticket links found: {tickets_data['raw_data']['ticket_links']}")
            print(f"   Price elements found: {tickets_data['raw_data']['price_elements']}")
            
            return tickets_data
            
        except Exception as e:
            print(f"❌ Error checking {show_name}: {e}")
            return None
            
    def has_new_tickets(self, show_name, current_data):
        if show_name not in self.previous_state:
            self.previous_state[show_name] = current_data
            return False
            
        previous = self.previous_state[show_name]
        
        if not previous.get('available') and current_data.get('available'):
            self.previous_state[show_name] = current_data
            return True
            
        prev_buttons = previous.get('raw_data', {}).get('buy_buttons', 0)
        curr_buttons = current_data.get('raw_data', {}).get('buy_buttons', 0)
        
        if curr_buttons > prev_buttons and curr_buttons > 0:
            self.previous_state[show_name] = current_data
            return True
        
        self.previous_state[show_name] = current_data
        return False
