import yt_dlp
import logging
from typing import List, Tuple, Optional, Dict
from .video_downloader import VideoDownloader

logger = logging.getLogger('dlr0.tiktok')

class TikTokService(VideoDownloader):
    """TikTok-specific video download service"""

    def download_video(self, url: str, format_id: str = None) -> Tuple[List[str], str, Optional[Dict]]:
        """
        Download a TikTok video with quality tracking

        Returns:
            Tuple of (filenames, title, quality_metrics)
        """
        logger.info(f"{'='*80}")
        logger.info(f"Starting TikTok download: {url}")

        info = self.get_video_info(url)
        title = info['title']
        logger.info(f"Video title: {title}")

        format_selector = format_id if format_id else 'best'
        ydl_opts = {
            'format': format_selector,
            'quiet': True,
        }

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

        logger.info(f"TikTok download completed: {output_path.name}")
        logger.info(f"{'='*80}")

        return [output_path.name], title, quality_metrics
