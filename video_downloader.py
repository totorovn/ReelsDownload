"""
Video Downloader Module
Downloads Facebook Reels using yt-dlp as a Python module
"""
import os
import re
import json
import threading
from pathlib import Path
from typing import Optional, List, Callable, Dict
from concurrent.futures import ThreadPoolExecutor, as_completed

import yt_dlp

import config
from cookie_manager import CookieManager


class VideoDownloader:
    """Downloads Facebook Reels using yt-dlp"""
    
    def __init__(self):
        self.cookie_manager = CookieManager()
        self.downloads_dir = config.DOWNLOADS_DIR
        self.cookies_file: Optional[Path] = None
        self._stop_flag = False
        self._current_progress: Dict[str, dict] = {}
        self._download_lock = threading.Lock()
    
    def _ensure_cookies_file(self) -> Optional[Path]:
        """Ensure we have a Netscape format cookies file for yt-dlp"""
        if self.cookies_file and self.cookies_file.exists():
            return self.cookies_file
        
        self.cookies_file = self.cookie_manager.export_cookies_netscape()
        return self.cookies_file
    
    def _get_output_template(self, subfolder: Optional[str] = None) -> str:
        """Get output path template for yt-dlp"""
        if subfolder:
            output_dir = self.downloads_dir / subfolder
        else:
            output_dir = self.downloads_dir
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Template: downloads/[subfolder]/[id]_[title].mp4
        return str(output_dir / "%(id)s_%(title).50s.%(ext)s")
    
    def _create_progress_hook(self, url: str, progress_callback: Optional[Callable]) -> Callable:
        """Create a progress hook function for yt-dlp"""
        def progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    # Calculate progress percentage
                    if 'total_bytes' in d and d['total_bytes']:
                        progress = (d['downloaded_bytes'] / d['total_bytes']) * 100
                    elif 'total_bytes_estimate' in d and d['total_bytes_estimate']:
                        progress = (d['downloaded_bytes'] / d['total_bytes_estimate']) * 100
                    else:
                        progress = 0
                    
                    self._current_progress[url] = {
                        'progress': progress,
                        'status': 'downloading'
                    }
                    
                    if progress_callback:
                        progress_callback(url, 'downloading', progress, 
                                        f"Downloading: {progress:.1f}%")
                except Exception:
                    pass
                    
            elif d['status'] == 'finished':
                self._current_progress[url] = {
                    'progress': 100,
                    'status': 'finished',
                    'filename': d.get('filename', '')
                }
                
                if progress_callback:
                    progress_callback(url, 'completed', 100, 'Download finished')
                    
            elif d['status'] == 'error':
                if progress_callback:
                    progress_callback(url, 'error', 0, 'Download error')
        
        return progress_hook
    
    def download_reel(self, url: str, subfolder: Optional[str] = None, 
                     progress_callback: Optional[Callable] = None) -> dict:
        """
        Download a single reel using yt-dlp Python module.
        
        Args:
            url: Facebook Reel URL
            subfolder: Optional subfolder within downloads directory
            progress_callback: Callback function(url, status, progress, message)
        
        Returns:
            dict with 'success', 'url', 'file', 'error' keys
        """
        result = {
            'success': False,
            'url': url,
            'file': None,
            'error': None
        }
        
        try:
            cookies_file = self._ensure_cookies_file()
            output_template = self._get_output_template(subfolder)
            
            if progress_callback:
                progress_callback(url, 'starting', 0, 'Starting download...')
            
            # yt-dlp options
            ydl_opts = {
                'format': 'best',
                'outtmpl': output_template,
                'noplaylist': True,
                'quiet': True,
                'no_warnings': True,
                'progress_hooks': [self._create_progress_hook(url, progress_callback)],
            }
            
            # Add cookies if available
            if cookies_file and cookies_file.exists():
                ydl_opts['cookiefile'] = str(cookies_file)
            
            # Download
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                
                if info:
                    result['success'] = True
                    # Get the actual filename
                    if 'requested_downloads' in info and info['requested_downloads']:
                        result['file'] = info['requested_downloads'][0].get('filepath')
                    elif '_filename' in info:
                        result['file'] = info['_filename']
                    else:
                        result['file'] = self._find_downloaded_file(url, subfolder)
                    
                    if progress_callback:
                        progress_callback(url, 'completed', 100, 'Download completed')
                else:
                    result['error'] = 'No video info returned'
                    if progress_callback:
                        progress_callback(url, 'error', 0, result['error'])
            
        except yt_dlp.utils.DownloadError as e:
            result['error'] = str(e)
            if progress_callback:
                progress_callback(url, 'error', 0, f"Download error: {str(e)[:100]}")
        except Exception as e:
            result['error'] = str(e)
            if progress_callback:
                progress_callback(url, 'error', 0, f"Error: {str(e)[:100]}")
        
        return result
    
    def _find_downloaded_file(self, url: str, subfolder: Optional[str] = None) -> Optional[str]:
        """Try to find the downloaded file based on video ID"""
        try:
            video_id = self._extract_video_id(url)
            if not video_id:
                return None
            
            search_dir = self.downloads_dir
            if subfolder:
                search_dir = search_dir / subfolder
            
            if not search_dir.exists():
                return None
            
            # Look for files starting with the video ID
            for file in search_dir.iterdir():
                if file.is_file() and video_id in file.stem:
                    return str(file)
            
            return None
        except Exception:
            return None
    
    def _extract_video_id(self, url: str) -> Optional[str]:
        """Extract video ID from Facebook Reel URL"""
        try:
            # Pattern 1: /reel/123456789
            match = re.search(r'/reel[s]?/(\d+)', url)
            if match:
                return match.group(1)
            
            # Pattern 2: URL ends with number
            match = re.search(r'/(\d+)/?(?:\?|$)', url)
            if match:
                return match.group(1)
            
            # Fallback: last path segment
            video_id = url.rstrip('/').split('/')[-1].split('?')[0]
            if video_id.isdigit():
                return video_id
            
            return None
        except Exception:
            return None
    
    def is_already_downloaded(self, url: str, subfolder: Optional[str] = None) -> bool:
        """Check if a reel has already been downloaded"""
        return self._find_downloaded_file(url, subfolder) is not None
    
    def count_downloaded_files(self, subfolder: Optional[str] = None) -> int:
        """Count number of downloaded video files in a folder"""
        files = self.list_downloaded_files(subfolder)
        return len(files)
    
    def get_download_stats(self, urls: List[str], subfolder: Optional[str] = None) -> dict:
        """Get download statistics for a list of URLs"""
        total = len(urls)
        downloaded = sum(1 for url in urls if self.is_already_downloaded(url, subfolder))
        pending = total - downloaded
        
        return {
            'total': total,
            'downloaded': downloaded,
            'pending': pending,
            'percentage': (downloaded / total * 100) if total > 0 else 0
        }
    
    def download_all(self, urls: List[str], subfolder: Optional[str] = None,
                    progress_callback: Optional[Callable] = None,
                    max_concurrent: int = 1,
                    skip_downloaded: bool = True) -> List[dict]:
        """
        Download multiple reels with optional multi-threading and skip logic.
        
        Args:
            urls: List of reel URLs
            subfolder: Optional subfolder
            progress_callback: Callback function(url, status, progress, message)
            max_concurrent: Maximum concurrent downloads (1-3 recommended)
            skip_downloaded: If True, skip already downloaded files
        
        Returns:
            List of result dicts
        """
        results = []
        self._stop_flag = False
        
        total = len(urls)
        
        # Filter out already downloaded if skip_downloaded is True
        urls_to_download = []
        skipped_count = 0
        
        if skip_downloaded:
            for url in urls:
                if self.is_already_downloaded(url, subfolder):
                    skipped_count += 1
                    results.append({
                        'success': True,
                        'url': url,
                        'file': self._find_downloaded_file(url, subfolder),
                        'error': None,
                        'skipped': True
                    })
                else:
                    urls_to_download.append(url)
        else:
            urls_to_download = urls
        
        print(f"Starting download: {len(urls_to_download)} to download, {skipped_count} skipped (already exist)")
        
        if not urls_to_download:
            return results
        
        download_total = len(urls_to_download)
        completed_count = [0]  # Use list to allow modification in nested function
        
        def download_with_callback(url: str, index: int) -> dict:
            """Download a single URL with progress tracking"""
            if self._stop_flag:
                return {'success': False, 'url': url, 'error': 'Stopped', 'file': None}
            
            def overall_callback(u, status, progress, message, **kwargs):
                with self._download_lock:
                    overall_progress = (completed_count[0] / download_total * 100) + (progress / download_total)
                    if progress_callback:
                        progress_callback(
                            u, status, progress, message,
                            overall_progress=overall_progress,
                            current=completed_count[0] + 1,
                            total=download_total,
                            skipped=skipped_count
                        )
            
            result = self.download_reel(url, subfolder, overall_callback)
            
            with self._download_lock:
                completed_count[0] += 1
                if result['success']:
                    print(f"  ✓ [{completed_count[0]}/{download_total}] {url}")
                else:
                    print(f"  ✗ [{completed_count[0]}/{download_total}] {result.get('error', 'unknown')[:50]}")
            
            return result
        
        # Use ThreadPoolExecutor for concurrent downloads
        if max_concurrent > 1:
            print(f"Using {max_concurrent} concurrent download threads")
            with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
                futures = {
                    executor.submit(download_with_callback, url, i): url 
                    for i, url in enumerate(urls_to_download)
                }
                
                for future in as_completed(futures):
                    if self._stop_flag:
                        executor.shutdown(wait=False, cancel_futures=True)
                        break
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        results.append({
                            'success': False,
                            'url': futures[future],
                            'error': str(e),
                            'file': None
                        })
        else:
            # Sequential download (safer for Facebook)
            for i, url in enumerate(urls_to_download):
                if self._stop_flag:
                    print("Download stopped by user")
                    break
                result = download_with_callback(url, i)
                results.append(result)
        
        # Summary
        success_count = sum(1 for r in results if r.get('success'))
        print(f"\nDownload complete: {success_count}/{len(results)} successful, {skipped_count} skipped")
        
        return results
    
    def stop_downloads(self):
        """Stop all ongoing downloads"""
        self._stop_flag = True
        self._current_progress.clear()
    
    def get_download_info(self, url: str) -> Optional[dict]:
        """Get information about a video without downloading"""
        try:
            cookies_file = self._ensure_cookies_file()
            
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            
            if cookies_file and cookies_file.exists():
                ydl_opts['cookiefile'] = str(cookies_file)
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                return info
            
        except Exception as e:
            print(f"Error getting video info: {e}")
            return None
    
    def list_downloaded_files(self, subfolder: Optional[str] = None) -> List[Path]:
        """List all downloaded files"""
        search_dir = self.downloads_dir
        if subfolder:
            search_dir = search_dir / subfolder
        
        if not search_dir.exists():
            return []
        
        video_extensions = {'.mp4', '.webm', '.mkv', '.avi', '.mov'}
        files = [
            f for f in search_dir.iterdir() 
            if f.is_file() and f.suffix.lower() in video_extensions
        ]
        
        return sorted(files, key=lambda x: x.stat().st_mtime, reverse=True)


# Convenience functions
def download_reels(urls: List[str], subfolder: Optional[str] = None) -> List[dict]:
    """Download a list of reels"""
    downloader = VideoDownloader()
    return downloader.download_all(urls, subfolder=subfolder)


def download_single_reel(url: str) -> dict:
    """Download a single reel"""
    downloader = VideoDownloader()
    return downloader.download_reel(url)


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python video_downloader.py <reel_url> [reel_url2] ...")
        sys.exit(1)
    
    urls = sys.argv[1:]
    results = download_reels(urls)
    
    print("\nResults:")
    for result in results:
        status = "✓" if result['success'] else "✗"
        print(f"  {status} {result['url']}")
        if result['error']:
            print(f"     Error: {result['error']}")
