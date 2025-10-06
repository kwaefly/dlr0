import yt_dlp
from typing import List, Tuple
from .video_downloader import VideoDownloader

class InstagramService(VideoDownloader):
    """Instagram-specific video download service"""

    def download_video(self, url: str, format_id: str = None) -> Tuple[List[str], str]:
        """Download Instagram video(s)"""
        info = self.get_video_info(url)
        title = info['title']

        ydl_opts = {
            'quiet': True,
        }

        if format_id:
            ydl_opts['format'] = format_id
        else:
            ydl_opts['format'] = 'best'

        output_path = self.generate_filename(title, extension='mp4')
        ydl_opts['outtmpl'] = str(output_path)

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        return [output_path.name], title
