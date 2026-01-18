import random
import time
import asyncio
from playwright.async_api import async_playwright, Browser, Page
from fake_useragent import UserAgent
from config import Config
import os

class BrowserController:
    def __init__(self):
        self.browser = None
        self.context = None
        self.page = None
        self.playwright = None
        self.ua = UserAgent()
        
    async def initialize(self):
        try:
            self.playwright = await async_playwright().start()
            
            os.makedirs(Config.USER_DATA_DIR, exist_ok=True)
            os.makedirs(Config.SCREENSHOTS_DIR, exist_ok=True)
            
            self.browser = await self.playwright.chromium.launch(
                headless=Config.HEADLESS,
                args=[
                    '--disable-blink-features=AutomationControlled',
                ]
            )
            
            self.context = await self.browser.new_context(
                viewport={'width': 1920, 'height': 1080},
                locale='en-US',
                timezone_id='America/New_York',
            )
            
            await self.context.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)
            
            self.page = await self.context.new_page()
            
        except Exception as e:
            print(f"Browser initialization error: {e}")
            raise
        
    async def human_delay(self, min_seconds=1, max_seconds=3):
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)
        
    async def random_mouse_movement(self):
        try:
            x = random.randint(100, 1800)
            y = random.randint(100, 900)
            await self.page.mouse.move(x, y)
            await self.human_delay(0.5, 1.5)
        except:
            pass
            
    async def navigate_to_url(self, url):
        await self.human_delay(2, 4)
        
        try:
            await self.page.goto(url, wait_until='domcontentloaded', timeout=30000)
            await self.human_delay(2, 5)
            
            await self.random_mouse_movement()
            
            scroll_distance = random.randint(100, 500)
            await self.page.evaluate(f'window.scrollBy(0, {scroll_distance})')
            await self.human_delay(1, 2)
            
            return True
        except Exception as e:
            print(f"Navigation error: {e}")
            return False
            
    async def take_screenshot(self, filename):
        try:
            filepath = os.path.join(Config.SCREENSHOTS_DIR, filename)
            await self.page.screenshot(path=filepath, full_page=True)
            print(f"Screenshot saved: {filepath}")
        except Exception as e:
            print(f"Screenshot error: {e}")
            
    async def get_page_content(self):
        try:
            return await self.page.content()
        except Exception as e:
            print(f"Error getting page content: {e}")
            return None
            
    async def close(self):
        try:
            if self.page:
                await self.page.close()
        except:
            pass
        try:
            if self.context:
                await self.context.close()
        except:
            pass
        try:
            if self.browser:
                await self.browser.close()
        except:
            pass
        try:
            if self.playwright:
                await self.playwright.stop()
        except:
            pass
