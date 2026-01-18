import json
from datetime import datetime

class Notifier:
    def __init__(self):
        pass
        
    def send_alert(self, show_name, ticket_data, platform="Broadway Direct"):
        alert_data = self._format_alert_json(show_name, ticket_data, platform)
        
        print(f"\n{'='*60}")
        print(f"🎭 NEW TICKETS DETECTED!")
        print(f"{'='*60}")
        print(json.dumps(alert_data, indent=2))
        print(f"{'='*60}\n")
        
        return True
        
    def _format_alert_json(self, show_name, ticket_data, platform):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        available_sections = []
        for section, data in ticket_data.get('sections', {}).items():
            if data.get('has_availability'):
                available_sections.append({
                    'section_name': section,
                    'seat_count': data.get('seat_count', 0),
                    'available': True
                })
        
        alert_json = {
            'alert_type': 'NEW_TICKETS',
            'timestamp': timestamp,
            'show': {
                'name': show_name,
                'platform': platform,
                'url': f"https://www.broadwaydirect.com/search/?q={show_name.replace(' ', '+')}"
            },
            'availability': {
                'has_tickets': ticket_data.get('available', False),
                'sections': available_sections,
                'total_sections_available': len(available_sections),
                'prices_found': ticket_data.get('prices_found', 0)
            },
            'metadata': {
                'check_time': timestamp,
                'detection_method': 'automated_monitoring'
            }
        }
        
        return alert_json
            
    def send_test_alert(self):
        test_data = {
            'available': True,
            'sections': {
                'Orchestra': {'has_availability': True, 'seat_count': 5},
                'Mezzanine': {'has_availability': True, 'seat_count': 3}
            },
            'prices_found': 8
        }
        
        return self.send_alert("Hamilton (TEST)", test_data, "Broadway Direct")
