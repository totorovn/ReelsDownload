"""
Cookie Manager Module
Handles Facebook login and cookie management using Selenium
"""
import json
import time
from pathlib import Path
from typing import Optional, List, Dict

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

import config


class CookieManager:
    """Manages Facebook cookies for authentication"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.cookies_file = config.COOKIES_FILE
    
    def _create_driver(self, headless: bool = False) -> webdriver.Chrome:
        """Create and configure Chrome WebDriver"""
        chrome_options = Options()
        
        for option in config.CHROME_OPTIONS:
            chrome_options.add_argument(option)
        
        if headless:
            chrome_options.add_argument("--headless=new")
        
        # Avoid detection
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Execute CDP commands to prevent detection
        driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                })
            """
        })
        
        driver.set_page_load_timeout(config.PAGE_LOAD_TIMEOUT)
        return driver
    
    def open_browser_for_login(self) -> bool:
        """
        Open browser for manual Facebook login.
        Returns True if cookies were saved successfully.
        """
        try:
            print("Opening browser for Facebook login...")
            self.driver = self._create_driver(headless=False)
            self.driver.get(config.FACEBOOK_LOGIN_URL)
            
            print("\n" + "="*50)
            print("Please login to Facebook manually.")
            print("After successful login, press Enter here to save cookies.")
            print("="*50 + "\n")
            
            # Wait for user to login (check for login indicators)
            start_time = time.time()
            logged_in = False
            
            while time.time() - start_time < config.LOGIN_WAIT_TIMEOUT:
                try:
                    # Check if user is logged in by looking for common post-login elements
                    current_url = self.driver.current_url
                    cookies = self.driver.get_cookies()
                    
                    # Check for Facebook session cookies
                    cookie_names = [c['name'] for c in cookies]
                    if 'c_user' in cookie_names and 'xs' in cookie_names:
                        logged_in = True
                        print("Login detected! Saving cookies...")
                        break
                    
                    time.sleep(2)
                except Exception as e:
                    time.sleep(2)
            
            if logged_in:
                return self.save_cookies()
            else:
                print("Login timeout. Please try again.")
                return False
                
        except Exception as e:
            print(f"Error during login: {e}")
            return False
        finally:
            if self.driver:
                self.driver.quit()
                self.driver = None
    
    def save_cookies(self) -> bool:
        """Save current browser cookies to file"""
        if not self.driver:
            print("No browser session active")
            return False
        
        try:
            cookies = self.driver.get_cookies()
            
            # Ensure data directory exists
            self.cookies_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(self.cookies_file, 'w', encoding='utf-8') as f:
                json.dump(cookies, f, indent=2, ensure_ascii=False)
            
            print(f"Cookies saved to {self.cookies_file}")
            print(f"Total cookies: {len(cookies)}")
            return True
            
        except Exception as e:
            print(f"Error saving cookies: {e}")
            return False
    
    def load_cookies(self) -> List[Dict]:
        """Load cookies from file"""
        try:
            if not self.cookies_file.exists():
                print("No cookies file found. Please login first.")
                return []
            
            with open(self.cookies_file, 'r', encoding='utf-8') as f:
                cookies = json.load(f)
            
            print(f"Loaded {len(cookies)} cookies from file")
            return cookies
            
        except Exception as e:
            print(f"Error loading cookies: {e}")
            return []
    
    def check_cookies_expiry(self) -> dict:
        """
        Check if cookies are expired.
        Returns dict with 'valid', 'expired', 'expires_in', 'message' keys.
        """
        cookies = self.load_cookies()
        
        if not cookies:
            return {
                'valid': False,
                'expired': True,
                'expires_in': 0,
                'message': 'Không có cookies. Vui lòng đăng nhập.'
            }
        
        current_time = time.time()
        essential_cookies = {'c_user': None, 'xs': None}
        earliest_expiry = None
        
        for cookie in cookies:
            name = cookie.get('name', '')
            expiry = cookie.get('expiry', 0)
            
            # Track essential Facebook session cookies
            if name in essential_cookies:
                essential_cookies[name] = {
                    'expiry': expiry,
                    'expired': expiry > 0 and expiry < current_time
                }
                
                # Find earliest expiry among essential cookies
                if expiry > 0:
                    if earliest_expiry is None or expiry < earliest_expiry:
                        earliest_expiry = expiry
        
        # Check if essential cookies exist
        if essential_cookies['c_user'] is None or essential_cookies['xs'] is None:
            return {
                'valid': False,
                'expired': True,
                'expires_in': 0,
                'message': 'Thiếu cookies cần thiết (c_user, xs). Vui lòng đăng nhập lại.'
            }
        
        # Check if any essential cookie is expired
        for name, info in essential_cookies.items():
            if info and info['expired']:
                return {
                    'valid': False,
                    'expired': True,
                    'expires_in': 0,
                    'message': f'Cookie {name} đã hết hạn. Vui lòng đăng nhập lại.'
                }
        
        # Calculate time until expiry
        if earliest_expiry:
            expires_in_seconds = earliest_expiry - current_time
            expires_in_hours = expires_in_seconds / 3600
            expires_in_days = expires_in_hours / 24
            
            if expires_in_seconds < 0:
                return {
                    'valid': False,
                    'expired': True,
                    'expires_in': 0,
                    'message': 'Cookies đã hết hạn. Vui lòng đăng nhập lại.'
                }
            elif expires_in_hours < 1:
                return {
                    'valid': True,
                    'expired': False,
                    'expires_in': int(expires_in_seconds / 60),
                    'message': f'Cookies sẽ hết hạn trong {int(expires_in_seconds / 60)} phút.'
                }
            elif expires_in_days < 1:
                return {
                    'valid': True,
                    'expired': False,
                    'expires_in': int(expires_in_hours),
                    'message': f'Cookies còn hiệu lực {int(expires_in_hours)} giờ.'
                }
            else:
                return {
                    'valid': True,
                    'expired': False,
                    'expires_in': int(expires_in_days),
                    'message': f'Cookies còn hiệu lực {int(expires_in_days)} ngày.'
                }
        
        # No expiry info - assume valid
        return {
            'valid': True,
            'expired': False,
            'expires_in': -1,
            'message': 'Cookies đang hoạt động (không có thông tin hết hạn).'
        }
    
    def apply_cookies(self, driver: webdriver.Chrome) -> bool:
        """Apply saved cookies to a browser session"""
        cookies = self.load_cookies()
        if not cookies:
            return False
        
        try:
            # First navigate to Facebook to set domain
            driver.get(config.FACEBOOK_LOGIN_URL)
            time.sleep(2)
            
            # Clear existing cookies
            driver.delete_all_cookies()
            
            # Add saved cookies
            for cookie in cookies:
                try:
                    # Remove problematic fields
                    cookie_clean = {k: v for k, v in cookie.items() 
                                   if k not in ['sameSite', 'expiry']}
                    driver.add_cookie(cookie_clean)
                except Exception as e:
                    # Some cookies may fail, continue with others
                    pass
            
            # Refresh to apply cookies
            driver.refresh()
            time.sleep(3)
            
            return self.is_logged_in(driver)
            
        except Exception as e:
            print(f"Error applying cookies: {e}")
            return False
    
    def is_logged_in(self, driver: Optional[webdriver.Chrome] = None) -> bool:
        """Check if currently logged in to Facebook"""
        check_driver = driver or self.driver
        if not check_driver:
            return False
        
        try:
            cookies = check_driver.get_cookies()
            cookie_names = [c['name'] for c in cookies]
            
            # c_user and xs are essential Facebook session cookies
            return 'c_user' in cookie_names and 'xs' in cookie_names
            
        except Exception:
            return False
    
    def has_valid_cookies(self) -> bool:
        """Check if we have valid, non-expired cookies"""
        if not self.cookies_file.exists():
            return False
        
        expiry_info = self.check_cookies_expiry()
        return expiry_info['valid']
    
    def export_cookies_netscape(self, output_file: Optional[Path] = None) -> Optional[Path]:
        """
        Export cookies in Netscape format for yt-dlp
        """
        cookies = self.load_cookies()
        if not cookies:
            return None
        
        output_file = output_file or (config.DATA_DIR / "cookies.txt")
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write("# Netscape HTTP Cookie File\n")
                f.write("# https://curl.haxx.se/rfc/cookie_spec.html\n")
                f.write("# This is a generated file! Do not edit.\n\n")
                
                for cookie in cookies:
                    domain = cookie.get('domain', '')
                    # Ensure domain starts with dot for subdomains
                    if not domain.startswith('.'):
                        domain = '.' + domain
                    
                    flag = "TRUE" if domain.startswith('.') else "FALSE"
                    path = cookie.get('path', '/')
                    secure = "TRUE" if cookie.get('secure', False) else "FALSE"
                    expiry = str(int(cookie.get('expiry', 0)))
                    name = cookie.get('name', '')
                    value = cookie.get('value', '')
                    
                    line = f"{domain}\t{flag}\t{path}\t{secure}\t{expiry}\t{name}\t{value}\n"
                    f.write(line)
            
            print(f"Cookies exported to Netscape format: {output_file}")
            return output_file
            
        except Exception as e:
            print(f"Error exporting cookies: {e}")
            return None


# Convenience functions
def login_and_save_cookies() -> bool:
    """Open browser for login and save cookies"""
    manager = CookieManager()
    return manager.open_browser_for_login()


def get_cookie_manager() -> CookieManager:
    """Get a CookieManager instance"""
    return CookieManager()


if __name__ == "__main__":
    # Test login
    login_and_save_cookies()
