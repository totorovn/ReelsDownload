"""
Facebook Reels Downloader - Configuration
"""
import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
DOWNLOADS_DIR = BASE_DIR / "downloads"

# Create directories if not exist
DATA_DIR.mkdir(exist_ok=True)
DOWNLOADS_DIR.mkdir(exist_ok=True)

# File paths
COOKIES_FILE = DATA_DIR / "cookies.json"
REELS_LINKS_FILE = DATA_DIR / "reels_links.json"

# Selenium settings
CHROME_OPTIONS = [
    "--start-maximized",
    "--disable-blink-features=AutomationControlled",
    "--disable-infobars",
    "--disable-dev-shm-usage",
    "--no-sandbox",
]

# Facebook URLs
FACEBOOK_LOGIN_URL = "https://www.facebook.com/"
FACEBOOK_MOBILE_URL = "https://m.facebook.com/"

# Timeouts (seconds)
PAGE_LOAD_TIMEOUT = 30
SCROLL_PAUSE_TIME = 2
LOGIN_WAIT_TIMEOUT = 300  # 5 minutes to login manually

# Download settings
VIDEO_FORMAT = "best"
MAX_CONCURRENT_DOWNLOADS = 3

# Flask settings
FLASK_HOST = "127.0.0.1"
FLASK_PORT = 5000
FLASK_DEBUG = True
