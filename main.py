"""
Facebook Reels Downloader - Main Entry Point (CLI)
"""
import sys
import argparse
from pathlib import Path

from cookie_manager import CookieManager, login_and_save_cookies
from reel_scraper import ReelScraper, scrape_reels
from video_downloader import VideoDownloader, download_reels
import config


def cmd_login(args):
    """Handle login command"""
    print("=" * 50)
    print("Facebook Login")
    print("=" * 50)
    
    success = login_and_save_cookies()
    
    if success:
        print("\n✓ Login successful! Cookies saved.")
        print(f"  Cookie file: {config.COOKIES_FILE}")
    else:
        print("\n✗ Login failed. Please try again.")
        sys.exit(1)


def cmd_scrape(args):
    """Handle scrape command"""
    profile_url = args.profile_url
    
    print("=" * 50)
    print(f"Scraping Reels from: {profile_url}")
    print("=" * 50)
    
    # Check for cookies
    cookie_manager = CookieManager()
    if not cookie_manager.has_valid_cookies():
        print("\n✗ No cookies found. Please login first:")
        print("  python main.py login")
        sys.exit(1)
    
    # Scrape
    scraper = ReelScraper()
    reels = scraper.scrape_profile_reels(
        profile_url,
        headless=args.headless,
        max_scrolls=args.max_scrolls
    )
    
    if reels:
        print(f"\n✓ Found {len(reels)} reels!")
        print(f"  Saved to: {config.REELS_LINKS_FILE}")
        
        if args.show_links:
            print("\nReel links:")
            for i, reel in enumerate(reels, 1):
                print(f"  {i}. {reel}")
    else:
        print("\n✗ No reels found.")


def cmd_download(args):
    """Handle download command"""
    print("=" * 50)
    print("Downloading Reels")
    print("=" * 50)
    
    # Get URLs to download
    urls = []
    
    if args.urls:
        urls = args.urls
    elif args.profile:
        # Load from saved file
        scraper = ReelScraper()
        saved = scraper.load_saved_reels(args.profile)
        if saved:
            urls = saved.get('reels', [])
        else:
            print(f"\n✗ No saved reels found for profile: {args.profile}")
            print("  Run: python main.py scrape <profile_url>")
            sys.exit(1)
    else:
        # Load all saved reels
        scraper = ReelScraper()
        all_saved = scraper.load_saved_reels()
        for profile_id, data in all_saved.items():
            urls.extend(data.get('reels', []))
    
    if not urls:
        print("\n✗ No URLs to download.")
        print("  Either provide URLs: python main.py download <url1> <url2> ...")
        print("  Or scrape first: python main.py scrape <profile_url>")
        sys.exit(1)
    
    print(f"\nDownloading {len(urls)} reels...")
    
    # Download
    downloader = VideoDownloader()
    results = downloader.download_all(urls, subfolder=args.profile)
    
    # Summary
    success_count = sum(1 for r in results if r['success'])
    print(f"\n{'=' * 50}")
    print(f"Download Complete: {success_count}/{len(results)} successful")
    print(f"Files saved to: {config.DOWNLOADS_DIR}")


def cmd_status(args):
    """Show status of saved data"""
    print("=" * 50)
    print("Status")
    print("=" * 50)
    
    # Cookie status
    cookie_manager = CookieManager()
    if cookie_manager.has_valid_cookies():
        print("\n✓ Cookies: Found")
        cookies = cookie_manager.load_cookies()
        print(f"  Total cookies: {len(cookies)}")
    else:
        print("\n✗ Cookies: Not found")
        print("  Run: python main.py login")
    
    # Scraped reels status
    scraper = ReelScraper()
    saved = scraper.load_saved_reels()
    if saved:
        print(f"\n✓ Scraped Profiles: {len(saved)}")
        for profile_id, data in saved.items():
            count = data.get('count', len(data.get('reels', [])))
            scraped_at = data.get('scraped_at', 'unknown')
            print(f"  - {profile_id}: {count} reels (scraped: {scraped_at})")
    else:
        print("\n✗ Scraped Reels: None")
        print("  Run: python main.py scrape <profile_url>")
    
    # Downloaded files
    downloader = VideoDownloader()
    files = downloader.list_downloaded_files()
    if files:
        print(f"\n✓ Downloaded Videos: {len(files)}")
        for f in files[:5]:
            print(f"  - {f.name}")
        if len(files) > 5:
            print(f"  ... and {len(files) - 5} more")
    else:
        print("\n✗ Downloaded Videos: None")


def cmd_server(args):
    """Start web server"""
    print("=" * 50)
    print("Starting Web Server")
    print("=" * 50)
    
    try:
        from app import app
        print(f"\n✓ Server running at: http://{config.FLASK_HOST}:{config.FLASK_PORT}")
        print("  Press Ctrl+C to stop")
        app.run(
            host=config.FLASK_HOST,
            port=config.FLASK_PORT,
            debug=config.FLASK_DEBUG
        )
    except ImportError:
        print("\n✗ Flask app not found. Make sure app.py exists.")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Facebook Reels Downloader",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py login                          # Login to Facebook
  python main.py scrape username                # Scrape reels from a profile
  python main.py download                       # Download all scraped reels
  python main.py download --profile username    # Download reels from specific profile
  python main.py server                         # Start web interface
  python main.py status                         # Show current status
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Commands')
    
    # Login command
    login_parser = subparsers.add_parser('login', help='Login to Facebook and save cookies')
    login_parser.set_defaults(func=cmd_login)
    
    # Scrape command
    scrape_parser = subparsers.add_parser('scrape', help='Scrape reels from a profile')
    scrape_parser.add_argument('profile_url', help='Facebook profile URL or username')
    scrape_parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    scrape_parser.add_argument('--max-scrolls', type=int, default=50, help='Maximum scroll iterations')
    scrape_parser.add_argument('--show-links', action='store_true', help='Show scraped links')
    scrape_parser.set_defaults(func=cmd_scrape)
    
    # Download command
    download_parser = subparsers.add_parser('download', help='Download reels')
    download_parser.add_argument('urls', nargs='*', help='Optional: specific URLs to download')
    download_parser.add_argument('--profile', help='Download reels from specific profile')
    download_parser.set_defaults(func=cmd_download)
    
    # Status command
    status_parser = subparsers.add_parser('status', help='Show status of saved data')
    status_parser.set_defaults(func=cmd_status)
    
    # Server command
    server_parser = subparsers.add_parser('server', help='Start web interface')
    server_parser.set_defaults(func=cmd_server)
    
    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        sys.exit(0)
    
    args.func(args)


if __name__ == "__main__":
    main()
