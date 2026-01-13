"""
Facebook Reels Downloader - Flask Web Application
"""
import os
import json
import threading
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_socketio import SocketIO, emit

import config
from cookie_manager import CookieManager
from reel_scraper import ReelScraper
from video_downloader import VideoDownloader

app = Flask(__name__, static_folder='static', template_folder='templates')
app.config['SECRET_KEY'] = 'facebook-reels-downloader-secret'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global instances
cookie_manager = CookieManager()
scraper = None
downloader = None
active_tasks = {}


# =============================================================================
# Routes
# =============================================================================

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


@app.route('/api/status')
def api_status():
    """Get current status"""
    # Check cookie expiry
    cookie_expiry = cookie_manager.check_cookies_expiry()
    
    status = {
        'logged_in': cookie_expiry['valid'],
        'cookies_count': 0,
        'cookie_expiry': cookie_expiry,
        'profiles': [],
        'downloads_count': 0
    }
    
    # Cookie info
    if status['logged_in']:
        cookies = cookie_manager.load_cookies()
        status['cookies_count'] = len(cookies)
    
    # Scraped profiles with download stats
    scraper_temp = ReelScraper()
    downloader_temp = VideoDownloader()
    saved = scraper_temp.load_saved_reels()
    
    for profile_id, data in saved.items():
        reels = data.get('reels', [])
        downloaded_count = downloader_temp.count_downloaded_files(profile_id)
        
        status['profiles'].append({
            'id': profile_id,
            'url': data.get('profile_url', ''),
            'count': data.get('count', 0),
            'scraped_at': data.get('scraped_at', ''),
            'downloaded': downloaded_count,
            'pending': max(0, len(reels) - downloaded_count)
        })
    
    # Downloaded files (total)
    files = downloader_temp.list_downloaded_files()
    status['downloads_count'] = len(files)
    
    return jsonify(status)


@app.route('/api/login/start', methods=['POST'])
def api_login_start():
    """Start login process - opens browser"""
    global active_tasks
    
    if 'login' in active_tasks:
        return jsonify({'error': 'Login already in progress'}), 400
    
    def login_thread():
        global active_tasks
        try:
            socketio.emit('login_status', {'status': 'opening_browser', 'message': 'Opening browser...'})
            
            success = cookie_manager.open_browser_for_login()
            
            if success:
                socketio.emit('login_status', {'status': 'success', 'message': 'Login successful!'})
            else:
                socketio.emit('login_status', {'status': 'failed', 'message': 'Login failed or cancelled'})
        except Exception as e:
            socketio.emit('login_status', {'status': 'error', 'message': str(e)})
        finally:
            if 'login' in active_tasks:
                del active_tasks['login']
    
    thread = threading.Thread(target=login_thread)
    thread.daemon = True
    thread.start()
    active_tasks['login'] = thread
    
    return jsonify({'status': 'started', 'message': 'Login process started. Please login in the browser.'})


@app.route('/api/scrape/start', methods=['POST'])
def api_scrape_start():
    """Start scraping reels from a profile"""
    global scraper, active_tasks
    
    if 'scrape' in active_tasks:
        return jsonify({'error': 'Scraping already in progress'}), 400
    
    data = request.json
    profile_url = data.get('profile_url')
    max_scrolls = data.get('max_scrolls', 200)  # Default 200
    show_browser = data.get('show_browser', False)  # Default: run headless
    
    # Validate max_scrolls
    try:
        max_scrolls = int(max_scrolls)
        max_scrolls = max(10, min(1000, max_scrolls))  # Clamp between 10-1000
    except:
        max_scrolls = 200
    
    # headless = NOT show_browser (if show_browser is True, headless is False)
    headless = not show_browser
    
    if not profile_url:
        return jsonify({'error': 'Profile URL is required'}), 400
    
    if not cookie_manager.has_valid_cookies():
        return jsonify({'error': 'Please login first'}), 401
    
    def scrape_thread():
        global scraper, active_tasks
        try:
            scraper = ReelScraper()
            
            def progress_callback(count, new_links):
                socketio.emit('scrape_progress', {
                    'status': 'scraping',
                    'count': count,
                    'new_links': new_links
                })
            
            mode_text = 'headless mode' if headless else 'visible mode'
            socketio.emit('scrape_progress', {'status': 'starting', 'message': f'Starting scraper (max {max_scrolls} scrolls, {mode_text})...'})
            
            reels = scraper.scrape_profile_reels(
                profile_url,
                headless=headless,
                max_scrolls=max_scrolls,
                callback=progress_callback
            )
            
            socketio.emit('scrape_progress', {
                'status': 'completed',
                'count': len(reels),
                'reels': reels
            })
            
        except Exception as e:
            socketio.emit('scrape_progress', {'status': 'error', 'message': str(e)})
        finally:
            scraper = None
            if 'scrape' in active_tasks:
                del active_tasks['scrape']
    
    thread = threading.Thread(target=scrape_thread)
    thread.daemon = True
    thread.start()
    active_tasks['scrape'] = thread
    
    return jsonify({'status': 'started', 'message': 'Scraping started'})


@app.route('/api/scrape/stop', methods=['POST'])
def api_scrape_stop():
    """Stop scraping"""
    global scraper
    if scraper:
        scraper.close()
        scraper = None
    return jsonify({'status': 'stopped'})


@app.route('/api/download/start', methods=['POST'])
def api_download_start():
    """Start downloading reels"""
    global downloader, active_tasks
    
    if 'download' in active_tasks:
        return jsonify({'error': 'Download already in progress'}), 400
    
    data = request.json
    urls = data.get('urls', [])
    profile_id = data.get('profile_id')
    max_concurrent = data.get('max_concurrent', 1)  # Default 1 (safe)
    
    # Validate max_concurrent (1-3)
    try:
        max_concurrent = int(max_concurrent)
        max_concurrent = max(1, min(3, max_concurrent))
    except:
        max_concurrent = 1
    
    # If no URLs provided, load from profile or all
    if not urls:
        scraper_temp = ReelScraper()
        if profile_id:
            saved = scraper_temp.load_saved_reels(profile_id)
            urls = saved.get('reels', [])
        else:
            all_saved = scraper_temp.load_saved_reels()
            for pid, pdata in all_saved.items():
                urls.extend(pdata.get('reels', []))
    
    if not urls:
        return jsonify({'error': 'No URLs to download'}), 400
    
    def download_thread():
        global downloader, active_tasks
        try:
            downloader = VideoDownloader()
            
            # Get initial stats
            stats = downloader.get_download_stats(urls, profile_id)
            
            def progress_callback(url, status, progress, message, **kwargs):
                socketio.emit('download_progress', {
                    'url': url,
                    'status': status,
                    'progress': progress,
                    'message': message,
                    'current': kwargs.get('current', 0),
                    'total': kwargs.get('total', len(urls)),
                    'overall_progress': kwargs.get('overall_progress', 0),
                    'skipped': kwargs.get('skipped', 0)
                })
            
            thread_info = f" ({max_concurrent} threads)" if max_concurrent > 1 else ""
            socketio.emit('download_progress', {
                'status': 'starting',
                'message': f'Starting download{thread_info}: {stats["pending"]} new, {stats["downloaded"]} already exist',
                'total': len(urls),
                'pending': stats['pending'],
                'already_downloaded': stats['downloaded']
            })
            
            results = downloader.download_all(
                urls,
                subfolder=profile_id,
                progress_callback=progress_callback,
                max_concurrent=max_concurrent,
                skip_downloaded=True
            )
            
            success_count = sum(1 for r in results if r.get('success'))
            skipped_count = sum(1 for r in results if r.get('skipped'))
            
            socketio.emit('download_progress', {
                'status': 'completed',
                'message': f'Download complete: {success_count} success, {skipped_count} skipped',
                'results': results
            })
            
        except Exception as e:
            socketio.emit('download_progress', {'status': 'error', 'message': str(e)})
        finally:
            downloader = None
            if 'download' in active_tasks:
                del active_tasks['download']
    
    thread = threading.Thread(target=download_thread)
    thread.daemon = True
    thread.start()
    active_tasks['download'] = thread
    
    return jsonify({'status': 'started', 'message': f'Downloading {len(urls)} reels'})


@app.route('/api/download/stop', methods=['POST'])
def api_download_stop():
    """Stop downloading"""
    global downloader
    if downloader:
        downloader.stop_downloads()
    return jsonify({'status': 'stopped'})


@app.route('/api/reels')
def api_reels():
    """Get all scraped reels"""
    scraper_temp = ReelScraper()
    saved = scraper_temp.load_saved_reels()
    return jsonify(saved)


@app.route('/api/reels/<profile_id>', methods=['DELETE'])
def api_delete_reels(profile_id):
    """Delete a profile from saved reels"""
    try:
        import json
        
        reels_file = config.REELS_LINKS_FILE
        
        if not reels_file.exists():
            return jsonify({'error': 'No saved reels found'}), 404
        
        with open(reels_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        if profile_id not in data:
            return jsonify({'error': f'Profile not found: {profile_id}'}), 404
        
        del data[profile_id]
        
        with open(reels_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        return jsonify({'status': 'deleted', 'profile_id': profile_id})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/downloads')
def api_downloads():
    """Get list of downloaded files"""
    downloader_temp = VideoDownloader()
    files = downloader_temp.list_downloaded_files()
    
    result = []
    for f in files:
        result.append({
            'name': f.name,
            'path': str(f),
            'size': f.stat().st_size,
            'modified': f.stat().st_mtime
        })
    
    return jsonify(result)


@app.route('/downloads/<path:filename>')
def serve_download(filename):
    """Serve downloaded file"""
    return send_from_directory(config.DOWNLOADS_DIR, filename)


@app.route('/api/open-folder', methods=['POST'])
def api_open_folder():
    """Open downloads folder in file explorer"""
    import subprocess
    import platform
    
    data = request.json or {}
    profile_id = data.get('profile_id')
    
    # Determine folder to open
    folder = config.DOWNLOADS_DIR
    if profile_id:
        subfolder = folder / profile_id
        if subfolder.exists():
            folder = subfolder
    
    folder.mkdir(parents=True, exist_ok=True)
    folder_path = str(folder)
    
    try:
        if platform.system() == 'Windows':
            subprocess.Popen(['explorer', folder_path])
        elif platform.system() == 'Darwin':  # macOS
            subprocess.Popen(['open', folder_path])
        else:  # Linux
            subprocess.Popen(['xdg-open', folder_path])
        
        return jsonify({'status': 'success', 'folder': folder_path})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/download/profile/<profile_id>', methods=['POST'])
def api_download_profile(profile_id):
    """Download all reels from a specific profile"""
    global downloader, active_tasks
    
    if 'download' in active_tasks:
        return jsonify({'error': 'Download already in progress'}), 400
    
    # Load reels for this profile
    scraper_temp = ReelScraper()
    saved = scraper_temp.load_saved_reels(profile_id)
    urls = saved.get('reels', [])
    
    if not urls:
        return jsonify({'error': f'No reels found for profile: {profile_id}'}), 404
    
    # Get max_concurrent from request
    data = request.json or {}
    max_concurrent = data.get('max_concurrent', 1)
    try:
        max_concurrent = int(max_concurrent)
        max_concurrent = max(1, min(3, max_concurrent))
    except:
        max_concurrent = 1
    
    def download_thread():
        global downloader, active_tasks
        try:
            downloader = VideoDownloader()
            
            # Get initial stats
            stats = downloader.get_download_stats(urls, profile_id)
            
            def progress_callback(url, status, progress, message, **kwargs):
                socketio.emit('download_progress', {
                    'url': url,
                    'status': status,
                    'progress': progress,
                    'message': message,
                    'current': kwargs.get('current', 0),
                    'total': kwargs.get('total', len(urls)),
                    'overall_progress': kwargs.get('overall_progress', 0),
                    'skipped': kwargs.get('skipped', 0),
                    'profile_id': profile_id
                })
            
            thread_info = f" ({max_concurrent} threads)" if max_concurrent > 1 else ""
            socketio.emit('download_progress', {
                'status': 'starting',
                'message': f'Download{thread_info}: {stats["pending"]} new, {stats["downloaded"]} exist',
                'total': len(urls),
                'pending': stats['pending'],
                'already_downloaded': stats['downloaded'],
                'profile_id': profile_id
            })
            
            # Use profile_id as subfolder
            results = downloader.download_all(
                urls,
                subfolder=profile_id,
                progress_callback=progress_callback,
                max_concurrent=max_concurrent,
                skip_downloaded=True
            )
            
            success_count = sum(1 for r in results if r.get('success'))
            skipped_count = sum(1 for r in results if r.get('skipped'))
            
            socketio.emit('download_progress', {
                'status': 'completed',
                'message': f'Done: {success_count} success, {skipped_count} skipped',
                'results': results,
                'profile_id': profile_id
            })
            
        except Exception as e:
            socketio.emit('download_progress', {'status': 'error', 'message': str(e)})
        finally:
            downloader = None
            if 'download' in active_tasks:
                del active_tasks['download']
    
    thread = threading.Thread(target=download_thread)
    thread.daemon = True
    thread.start()
    active_tasks['download'] = thread
    
    return jsonify({
        'status': 'started', 
        'message': f'Downloading {len(urls)} reels to folder: {profile_id}',
        'profile_id': profile_id
    })


# =============================================================================
# SocketIO Events
# =============================================================================

@socketio.on('connect')
def handle_connect():
    """Handle client connection"""
    print('Client connected')
    emit('connected', {'status': 'connected'})


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection"""
    print('Client disconnected')


# =============================================================================
# Main
# =============================================================================

if __name__ == '__main__':
    # Ensure directories exist
    config.DATA_DIR.mkdir(exist_ok=True)
    config.DOWNLOADS_DIR.mkdir(exist_ok=True)
    
    # Create templates directory if needed
    templates_dir = Path(__file__).parent / 'templates'
    templates_dir.mkdir(exist_ok=True)
    
    static_dir = Path(__file__).parent / 'static'
    static_dir.mkdir(exist_ok=True)
    
    print(f"Starting server at http://{config.FLASK_HOST}:{config.FLASK_PORT}")
    socketio.run(app, host=config.FLASK_HOST, port=config.FLASK_PORT, debug=config.FLASK_DEBUG)
