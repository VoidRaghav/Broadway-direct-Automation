import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    CHECK_INTERVAL_MIN = int(os.getenv('CHECK_INTERVAL_MIN', 3))
    CHECK_INTERVAL_MAX = int(os.getenv('CHECK_INTERVAL_MAX', 7))
    
    SHOWS_TO_MONITOR = os.getenv('SHOWS_TO_MONITOR', 'Hamilton').split(',')
    
    HEADLESS = os.getenv('HEADLESS', 'false').lower() == 'true'
    
    SECTIONS_TO_MONITOR = ['Orchestra', 'Mezzanine']
    
    USER_DATA_DIR = './playwright-state'
    SCREENSHOTS_DIR = './screenshots'
