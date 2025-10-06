import yt_dlp
from typing import List, Tuple
from .video_downloader import VideoDownloader

class TwitterService(VideoDownloader):
    """Twitter/X-specific video download service"""

    def get_video_urls(self, url: str) -> Tuple[List[str], str]:
        """Extract video URLs from Twitter/X post using yt-dlp"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
            'format': 'best',
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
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

            return video_urls, info.get('title', 'video')

    def download_video(self, url: str) -> Tuple[List[str], str]:
        """Download video(s) from Twitter/X post"""
        video_urls, title = self.get_video_urls(url)

        if not video_urls:
            raise ValueError("No video found at URL")

        downloaded_files = []

        for idx, video_url in enumerate(video_urls, 1):
            if len(video_urls) > 1:
                output_path = self.generate_filename(title, index=idx)
            else:
                output_path = self.generate_filename(title)

            # Download video using ffmpeg
            self.download_with_ffmpeg(video_url, str(output_path))
            downloaded_files.append(output_path.name)

        return downloaded_files, title
