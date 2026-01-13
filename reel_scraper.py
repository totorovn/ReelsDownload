"""
Reel Scraper Module
Scrapes Facebook Reel links from a user profile using Selenium
Optimized for profile.php?id=xxx format and Reels tab
"""
import json
import time
import re
from pathlib import Path
from typing import Optional, List, Set
from urllib.parse import urlparse, urljoin, parse_qs, urlencode

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

import config
from cookie_manager import CookieManager


class ReelScraper:
    """Scrapes Facebook Reel links from user profiles"""
    
    def __init__(self):
        self.driver: Optional[webdriver.Chrome] = None
        self.cookie_manager = CookieManager()
        self.collected_links: Set[str] = set()
        self.reels_file = config.REELS_LINKS_FILE
    
    def _create_driver(self, headless: bool = False) -> webdriver.Chrome:
        """Create and configure Chrome WebDriver"""
        chrome_options = Options()
        
        for option in config.CHROME_OPTIONS:
            chrome_options.add_argument(option)
        
        if headless:
            chrome_options.add_argument("--headless=new")
        
        # Disable notifications popup
        chrome_options.add_argument("--disable-notifications")
        
        # Avoid detection
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option("useAutomationExtension", False)
        
        # Block notification permission popup
        prefs = {
            "profile.default_content_setting_values.notifications": 1,  # 1=allow, 2=block
            "profile.default_content_setting_values.geolocation": 2,
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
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
    
    def _normalize_profile_url(self, profile_url: str) -> str:
        """Normalize profile URL to standard format"""
        profile_url = profile_url.strip()
        
        # Ensure it's a Facebook URL
        if 'facebook.com' not in profile_url:
            profile_url = f"https://www.facebook.com/{profile_url}"
        
        # Ensure https
        if not profile_url.startswith('http'):
            profile_url = 'https://' + profile_url
        
        return profile_url
    
    def _get_reels_tab_url(self, profile_url: str) -> str:
        """
        Convert profile URL to reels tab URL.
        Handles both:
        - https://www.facebook.com/username -> /username/reels
        - https://www.facebook.com/profile.php?id=xxx -> profile.php?id=xxx&sk=reels_tab
        """
        profile_url = self._normalize_profile_url(profile_url)
        
        # Parse URL
        parsed = urlparse(profile_url)
        
        # Check if it's profile.php format
        if 'profile.php' in parsed.path:
            # Parse existing query params
            query_params = parse_qs(parsed.query)
            
            # Add/update sk parameter for reels tab
            query_params['sk'] = ['reels_tab']
            
            # Rebuild URL
            new_query = urlencode(query_params, doseq=True)
            reels_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}?{new_query}"
            return reels_url
        else:
            # Username format: add /reels
            profile_url = profile_url.rstrip('/')
            
            # Remove existing /reels if present
            if '/reels' in profile_url:
                return profile_url
            
            return f"{profile_url}/reels"
    
    def _handle_popups(self):
        """Handle Facebook popups like notification permission, cookie consent, etc."""
        if not self.driver:
            return
        
        print("Checking for popups...")
        
        popup_selectors = [
            # Notification popup - Allow button
            "//div[@aria-label='Allow']",
            "//button[contains(text(), 'Allow')]",
            "//span[text()='Allow']//ancestor::div[@role='button']",
            
            # Notification popup - Not Now / Block
            "//div[@aria-label='Not Now']",
            "//div[@aria-label='Block']",
            "//button[contains(text(), 'Not Now')]",
            
            # Cookie consent
            "//button[contains(text(), 'Accept')]",
            "//button[contains(text(), 'Allow essential and optional cookies')]",
            "//button[@data-cookiebanner='accept_button']",
            
            # Close buttons
            "//div[@aria-label='Close']",
            "//div[@aria-label='Đóng']",
        ]
        
        for selector in popup_selectors:
            try:
                elements = self.driver.find_elements(By.XPATH, selector)
                for element in elements:
                    if element.is_displayed():
                        print(f"Dismissing popup with: {selector}")
                        element.click()
                        time.sleep(1)
                        return  # Only dismiss one popup at a time
            except Exception:
                continue
    
    def open_profile(self, profile_url: str, headless: bool = False) -> bool:
        """Open Facebook profile with saved cookies"""
        try:
            print(f"Opening profile: {profile_url}")
            
            self.driver = self._create_driver(headless=headless)
            
            # Apply saved cookies
            if not self.cookie_manager.apply_cookies(self.driver):
                print("Failed to apply cookies. Please login first.")
                return False
            
            # Verify login
            if not self.cookie_manager.is_logged_in(self.driver):
                print("Not logged in. Please login first.")
                return False
            
            # Handle any popups
            self._handle_popups()
            time.sleep(1)
            
            print("Successfully logged in with saved cookies")
            return True
            
        except Exception as e:
            print(f"Error opening profile: {e}")
            return False
    
    def navigate_to_reels(self, profile_url: str) -> bool:
        """Navigate to the Reels tab of a profile"""
        if not self.driver:
            print("Browser not initialized")
            return False
        
        try:
            reels_url = self._get_reels_tab_url(profile_url)
            print(f"Navigating to Reels tab: {reels_url}")
            
            self.driver.get(reels_url)
            time.sleep(4)  # Wait for page to load
            
            # Handle popups that might appear
            self._handle_popups()
            time.sleep(1)
            
            # Verify we're on the reels page
            current_url = self.driver.current_url
            print(f"Current URL: {current_url}")
            
            # DEBUG: Save page source snippet for analysis
            page_source = self.driver.page_source
            print(f"DEBUG: Page source length: {len(page_source)} chars")
            print(f"DEBUG: Contains 'reel': {'reel' in page_source.lower()}")
            print(f"DEBUG: Contains 'Reels': {'Reels' in page_source}")
            
            # Count occurrences of reel patterns
            import re
            reel_count = len(re.findall(r'/reel/\d+', page_source))
            reels_count = len(re.findall(r'/reels/\d+', page_source))
            reel_id_count = len(re.findall(r'reel_id', page_source))
            print(f"DEBUG: Found patterns - /reel/ID: {reel_count}, /reels/ID: {reels_count}, reel_id: {reel_id_count}")
            
            # Check for reels indicators
            if 'reels' in current_url.lower() or 'sk=reels_tab' in current_url:
                print("✓ Successfully navigated to Reels tab")
                return True
            
            # Try clicking Reels tab if direct navigation didn't work
            try:
                reels_tab_selectors = [
                    "//a[contains(@href, 'reels_tab')]",
                    "//a[contains(@href, '/reels')]",
                    "//span[text()='Reels']//ancestor::a",
                    "//div[text()='Reels']//ancestor::a",
                    "//a[.//span[contains(text(), 'Reels')]]",
                ]
                
                for selector in reels_tab_selectors:
                    try:
                        tabs = self.driver.find_elements(By.XPATH, selector)
                        for tab in tabs:
                            href = tab.get_attribute('href') or ''
                            if 'reel' in href.lower():
                                print(f"Clicking Reels tab: {href}")
                                tab.click()
                                time.sleep(3)
                                return True
                    except Exception:
                        continue
            except Exception as e:
                print(f"Could not find Reels tab to click: {e}")
            
            # Continue anyway - might already be on reels
            return True
            
        except Exception as e:
            print(f"Error navigating to reels: {e}")
            return False
    
    def _extract_reel_links_from_page(self) -> Set[str]:
        """Extract reel links from current page content"""
        links = set()
        
        if not self.driver:
            return links
        
        try:
            print("\n" + "="*50)
            print("DEBUG: Starting link extraction...")
            print("="*50)
            
            # Method 1: Find all links that contain 'reel' in the URL
            all_links = self.driver.find_elements(By.TAG_NAME, 'a')
            print(f"DEBUG: Found {len(all_links)} total <a> tags on page")
            
            reel_links_found = 0
            for link in all_links:
                try:
                    href = link.get_attribute('href')
                    if href and self._is_reel_link(href):
                        normalized = self._normalize_reel_link(href)
                        if normalized:
                            links.add(normalized)
                            reel_links_found += 1
                except Exception:
                    continue
            print(f"DEBUG: Method 1 (href scan) found {reel_links_found} reel links")
            
            # Method 2: Search page source for reel links with regex
            page_source = self.driver.page_source
            
            # DEBUG: Check for various FB patterns
            print(f"DEBUG: Page contains 'video': {'video' in page_source.lower()}")
            print(f"DEBUG: Page contains 'watch': {'watch' in page_source.lower()}")
            
            # Pattern for /reel/123456 or /reels/123456
            reel_patterns = [
                r'https?://(?:www\.)?facebook\.com/reel/(\d+)',
                r'https?://(?:www\.)?facebook\.com/reels/(\d+)',
                r'/reel/(\d+)',
                r'"reel_id":"(\d+)"',
                r'"reelId":"(\d+)"',  # Alternative format
                r'"video_id":"(\d+)"',  # Video ID format
            ]
            
            for pattern in reel_patterns:
                matches = re.findall(pattern, page_source)
                if matches:
                    print(f"DEBUG: Pattern '{pattern}' found {len(matches)} matches")
                for reel_id in matches:
                    link = f"https://www.facebook.com/reel/{reel_id}"
                    links.add(link)
            
            # Method 3: Find video elements that might be reels
            try:
                video_containers = self.driver.find_elements(
                    By.XPATH, 
                    "//a[contains(@href, '/reel/') or contains(@href, '/reels/')]"
                )
                print(f"DEBUG: Method 3 (XPATH) found {len(video_containers)} video containers")
                for container in video_containers:
                    href = container.get_attribute('href')
                    if href:
                        normalized = self._normalize_reel_link(href)
                        if normalized:
                            links.add(normalized)
            except Exception as e:
                print(f"DEBUG: Method 3 error: {e}")
            
            # Method 4: Look for data attributes that might contain reel IDs
            try:
                elements_with_data = self.driver.find_elements(By.XPATH, "//*[@data-video-id]")
                print(f"DEBUG: Found {len(elements_with_data)} elements with data-video-id")
            except Exception:
                pass
            
            print(f"DEBUG: Total unique links collected: {len(links)}")
            if links:
                print(f"DEBUG: Sample links: {list(links)[:3]}")
            print("="*50 + "\n")
            
        except Exception as e:
            print(f"Error extracting links: {e}")
            import traceback
            traceback.print_exc()
        
        return links
    
    def _is_reel_link(self, url: str) -> bool:
        """Check if URL is a Facebook Reel link"""
        if not url:
            return False
        
        reel_patterns = [
            r'facebook\.com/reel/\d+',
            r'facebook\.com/reels/\d+',
            r'fb\.watch/',
        ]
        
        for pattern in reel_patterns:
            if re.search(pattern, url):
                return True
        
        return False
    
    def _normalize_reel_link(self, url: str) -> Optional[str]:
        """Normalize reel link to standard format"""
        try:
            # Extract reel ID
            match = re.search(r'/reel(?:s)?/(\d+)', url)
            if match:
                reel_id = match.group(1)
                return f"https://www.facebook.com/reel/{reel_id}"
            return None
        except Exception:
            return None
    
    def scroll_to_bottom(self, max_scrolls: int = 100, callback=None) -> bool:
        """
        Scroll the page until no more content loads.
        Returns True when scrolling is complete.
        
        Args:
            max_scrolls: Maximum number of scroll iterations
            callback: Progress callback function
        """
        if not self.driver:
            print("Browser not initialized")
            return False
        
        print("=" * 50)
        print("PHASE 1: Scrolling to load all content...")
        print("=" * 50)
        
        last_height = 0
        same_height_count = 0
        scroll_count = 0
        
        while scroll_count < max_scrolls:
            # Handle any popups that might appear
            if scroll_count % 5 == 0:
                self._handle_popups()
            
            # Get current scroll height
            current_height = self.driver.execute_script("return document.body.scrollHeight")
            
            # Check if we've reached the bottom
            if current_height == last_height:
                same_height_count += 1
                if same_height_count >= 5:
                    print(f"✓ Reached end of page after {scroll_count} scrolls")
                    return True
            else:
                same_height_count = 0
            
            last_height = current_height
            
            # Scroll to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            # Also try keyboard scroll for better loading
            try:
                body = self.driver.find_element(By.TAG_NAME, 'body')
                body.send_keys(Keys.END)
                body.send_keys(Keys.PAGE_DOWN)
            except Exception:
                pass
            
            # Wait for content to load
            time.sleep(config.SCROLL_PAUSE_TIME)
            
            scroll_count += 1
            
            # Progress update
            if scroll_count % 5 == 0:
                print(f"  Scroll {scroll_count}/{max_scrolls} - Page height: {current_height}px")
                if callback:
                    callback(scroll_count, current_height)
        
        print(f"⚠ Reached max scrolls ({max_scrolls})")
        return True
    
    def collect_all_links(self) -> List[str]:
        """
        Collect all reel links after scrolling is complete.
        Scrolls back to top and collects links section by section.
        """
        if not self.driver:
            return []
        
        print("=" * 50)
        print("PHASE 2: Collecting all reel links...")
        print("=" * 50)
        
        self.collected_links = set()
        
        # First, scroll back to top
        print("Scrolling back to top...")
        self.driver.execute_script("window.scrollTo(0, 0);")
        time.sleep(2)
        
        # Collect links while scrolling down slowly
        scroll_position = 0
        viewport_height = self.driver.execute_script("return window.innerHeight")
        page_height = self.driver.execute_script("return document.body.scrollHeight")
        
        while scroll_position < page_height:
            # Collect links at current position
            new_links = self._extract_reel_links_from_page()
            new_count = len(new_links - self.collected_links)
            
            if new_count > 0:
                print(f"  Found {new_count} new reels at position {scroll_position}px. Total: {len(self.collected_links) + new_count}")
            
            self.collected_links.update(new_links)
            
            # Scroll down by half viewport
            scroll_position += viewport_height // 2
            self.driver.execute_script(f"window.scrollTo(0, {scroll_position});")
            time.sleep(0.5)
            
            # Update page height (might have changed)
            page_height = self.driver.execute_script("return document.body.scrollHeight")
        
        # Final collection at bottom
        final_links = self._extract_reel_links_from_page()
        self.collected_links.update(final_links)
        
        print(f"\n✓ Collection complete. Total reels found: {len(self.collected_links)}")
        return list(self.collected_links)
    
    def scroll_and_collect(self, max_scrolls: int = 100, callback=None) -> List[str]:
        """
        Complete scroll and collect workflow:
        1. First scroll to bottom to load all content
        2. Then collect all links
        
        Args:
            max_scrolls: Maximum number of scroll iterations
            callback: Optional callback function for progress updates
        
        Returns:
            List of collected reel links
        """
        if not self.driver:
            print("Browser not initialized")
            return []
        
        # Phase 1: Scroll to load all content
        self.scroll_to_bottom(max_scrolls=max_scrolls, callback=callback)
        
        # Small pause before collecting
        time.sleep(2)
        
        # Phase 2: Collect all links
        reels = self.collect_all_links()
        
        if callback and reels:
            callback(len(reels), reels)
        
        return reels
    
    def scrape_profile_reels(self, profile_url: str, headless: bool = False, 
                            max_scrolls: int = 100, callback=None) -> List[str]:
        """
        Complete workflow to scrape all reels from a profile.
        
        Args:
            profile_url: Facebook profile URL (supports both username and profile.php?id=xxx)
            headless: Run browser in headless mode
            max_scrolls: Maximum scroll iterations
            callback: Progress callback function
        
        Returns:
            List of reel URLs
        """
        try:
            # Open profile with cookies
            if not self.open_profile(profile_url, headless=headless):
                return []
            
            # Navigate to reels tab
            if not self.navigate_to_reels(profile_url):
                return []
            
            # Wait for page to stabilize
            time.sleep(3)
            
            # Handle any initial popups
            self._handle_popups()
            
            # Scroll and collect (2-phase process)
            reels = self.scroll_and_collect(max_scrolls=max_scrolls, callback=callback)
            
            # Save results
            if reels:
                self.save_reels(profile_url, reels)
            else:
                print("⚠ No reels found. The profile might not have public reels.")
            
            return reels
            
        except Exception as e:
            print(f"Error scraping profile: {e}")
            import traceback
            traceback.print_exc()
            return []
        finally:
            self.close()
    
    def save_reels(self, profile_url: str, reels: List[str]) -> bool:
        """Save scraped reels to file"""
        try:
            # Load existing data
            existing_data = {}
            if self.reels_file.exists():
                with open(self.reels_file, 'r', encoding='utf-8') as f:
                    existing_data = json.load(f)
            
            # Extract profile identifier
            profile_id = self._extract_profile_id(profile_url)
            
            # Update with new data
            existing_data[profile_id] = {
                'profile_url': profile_url,
                'reels': reels,
                'count': len(reels),
                'scraped_at': time.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            # Save
            self.reels_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.reels_file, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, indent=2, ensure_ascii=False)
            
            print(f"✓ Saved {len(reels)} reels to {self.reels_file}")
            return True
            
        except Exception as e:
            print(f"Error saving reels: {e}")
            return False
    
    def _extract_profile_id(self, profile_url: str) -> str:
        """Extract profile identifier from URL"""
        try:
            parsed = urlparse(profile_url)
            
            # Check for profile.php?id=xxx format
            if 'profile.php' in parsed.path:
                query_params = parse_qs(parsed.query)
                if 'id' in query_params:
                    return f"profile_{query_params['id'][0]}"
            
            # Username format
            path = parsed.path.strip('/')
            # Remove 'reels' suffix if present
            path = re.sub(r'/reels?/?$', '', path)
            return path or 'unknown'
            
        except Exception:
            return 'unknown'
    
    def load_saved_reels(self, profile_id: Optional[str] = None) -> dict:
        """Load saved reels from file"""
        try:
            if not self.reels_file.exists():
                return {}
            
            with open(self.reels_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if profile_id:
                return data.get(profile_id, {})
            return data
            
        except Exception as e:
            print(f"Error loading reels: {e}")
            return {}
    
    def close(self):
        """Close browser"""
        if self.driver:
            try:
                self.driver.quit()
            except Exception:
                pass
            self.driver = None


# Convenience functions
def scrape_reels(profile_url: str, headless: bool = False, max_scrolls: int = 100) -> List[str]:
    """Scrape reels from a Facebook profile"""
    scraper = ReelScraper()
    return scraper.scrape_profile_reels(profile_url, headless=headless, max_scrolls=max_scrolls)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python reel_scraper.py <profile_url>")
        print("Example: python reel_scraper.py https://www.facebook.com/profile.php?id=61584863986047")
        sys.exit(1)
    
    profile_url = sys.argv[1]
    reels = scrape_reels(profile_url)
    
    print(f"\n{'='*50}")
    print(f"Found {len(reels)} reels:")
    print('='*50)
    for i, reel in enumerate(reels, 1):
        print(f"{i}. {reel}")
