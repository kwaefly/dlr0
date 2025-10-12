import yt_dlp
import logging
from typing import List, Tuple, Optional, Dict
from pathlib import Path
from .video_downloader import VideoDownloader

logger = logging.getLogger('dlr0.instagram')

class InstagramService(VideoDownloader):
    """Instagram-specific video download service"""

    def __init__(self, photos_dir: Path = None):
        """Initialize Instagram service with optional cookie support"""
        super().__init__(photos_dir)
        # Path to Instagram cookies (if user wants to download stories/private content)
        self.cookies_path = Path.home() / ".config" / "dlr0" / "instagram_cookies.txt"

    def get_video_info(self, url: str) -> Dict:
        """Get video metadata with cookie support for authenticated content"""
        logger.info(f"Fetching video info for: {url}")
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
            # Add headers to avoid Instagram bot detection
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            }
        }

        # Add cookies if available (needed for stories/private content)
        if self.cookies_path.exists():
            ydl_opts['cookiefile'] = str(self.cookies_path)
            logger.debug("Using Instagram cookies for authentication")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                'title': info.get('title', 'video'),
                'duration': info.get('duration'),
                'thumbnail': info.get('thumbnail'),
                'uploader': info.get('uploader'),
                'upload_date': info.get('upload_date'),
            }

    def download_video(self, url: str, format_id: str = None) -> Tuple[List[str], str, Optional[Dict]]:
        """
        Download Instagram video(s) with quality tracking

        Returns:
            Tuple of (filenames, title, quality_metrics)
        """
        logger.info(f"{'='*80}")
        logger.info(f"Starting Instagram download: {url}")

        info = self.get_video_info(url)
        title = info['title']
        logger.info(f"Video title: {title}")

        format_selector = format_id if format_id else 'best'
        ydl_opts = {
            'format': format_selector,
            'quiet': True,
            # Add headers to avoid Instagram bot detection
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-us,en;q=0.5',
                'Sec-Fetch-Mode': 'navigate',
            }
        }

        # Add cookies if available (for stories/private content)
        if self.cookies_path.exists():
            ydl_opts['cookiefile'] = str(self.cookies_path)
            logger.info(f"Using Instagram cookies for authentication")
        elif 'stories' in url.lower():
            # Only warn about cookies for stories
            logger.warning(f"Instagram stories require authentication. Save cookies to: {self.cookies_path}")

        output_path = self.generate_filename(title, extension='mp4')
        ydl_opts['outtmpl'] = str(output_path)

        logger.info(f"Downloading with format: {format_selector}")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        logger.info("Download completed!")

        # Analyze quality with universal method
        quality_metrics = self.analyze_and_compare_quality(
            file_path=output_path,
            url=url,
            format_selector=format_selector
        )

        logger.info(f"Instagram download completed: {output_path.name}")
        logger.info(f"{'='*80}")

        return [output_path.name], title, quality_metrics
