import yt_dlp
import logging
from typing import List, Tuple, Dict, Optional
from pathlib import Path
from .video_downloader import VideoDownloader

logger = logging.getLogger('dlr0.twitter')

class TwitterService(VideoDownloader):
    """Twitter/X-specific video download service"""

    def get_video_info(self, url: str) -> Dict:
        """Extract full video info from Twitter/X post using yt-dlp"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
            'format': 'best',
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            # Extract username (uploader_id is the @username without @)
            username = info.get('uploader_id') or info.get('uploader', 'video')
            title = info.get('title', 'video')

            # Get video URLs
            video_urls = []

            if info.get('_type') == 'playlist' and 'entries' in info:
                for entry in info['entries']:
                    if 'formats' in entry:
                        best_format = max(
                            (f for f in entry['formats'] if f.get('url') and f.get('ext') == 'mp4'),
                            key=lambda f: f.get('height', 0),
                            default=None
                        )
                        if best_format:
                            video_urls.append(best_format['url'])
                    elif 'url' in entry:
                        video_urls.append(entry['url'])
            elif 'formats' in info:
                best_format = max(
                    (f for f in info['formats'] if f.get('url') and f.get('ext') == 'mp4'),
                    key=lambda f: f.get('height', 0),
                    default=None
                )
                if best_format:
                    video_urls.append(best_format['url'])
            elif 'url' in info:
                video_urls.append(info['url'])

            return {
                'video_urls': video_urls,
                'title': title,
                'username': username,
                'uploader': info.get('uploader'),
            }

    def download_video(self, url: str) -> Tuple[List[str], str, Optional[List[Dict]]]:
        """
        Download video(s) from Twitter/X post with quality tracking

        Returns:
            Tuple of (filenames, title, quality_metrics_list)
        """
        logger.info(f"{'='*80}")
        logger.info(f"Starting Twitter/X download: {url}")

        # Get video info
        info = self.get_video_info(url)
        video_urls = info['video_urls']
        title = info['title']
        username = info['username']

        logger.info(f"Account: @{username}")
        logger.info(f"Tweet: {title}")
        logger.info(f"Found {len(video_urls)} video(s)")

        if not video_urls:
            raise ValueError("No video found at URL")

        downloaded_files = []
        quality_metrics_list = []

        for idx, video_url in enumerate(video_urls, 1):
            # Use username in filename instead of display name
            filename_title = f"{username} - {title}"

            if len(video_urls) > 1:
                output_path = self.generate_filename(filename_title, index=idx)
            else:
                output_path = self.generate_filename(filename_title)

            logger.info(f"Downloading video {idx}/{len(video_urls)}: {output_path.name}")

            # Download video using ffmpeg with stream copy
            self.download_with_ffmpeg(video_url, str(output_path))
            downloaded_files.append(output_path.name)

            # Analyze quality with universal method
            quality_metrics = self.analyze_and_compare_quality(
                file_path=output_path,
                url=url,
                format_selector='best'
            )

            if quality_metrics:
                quality_metrics_list.append(quality_metrics)

        logger.info(f"Twitter/X download completed: {len(downloaded_files)} file(s)")
        logger.info(f"{'='*80}")

        return downloaded_files, title, quality_metrics_list
