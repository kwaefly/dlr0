import yt_dlp
from typing import List, Dict, Tuple
from pathlib import Path
from .video_downloader import VideoDownloader

class YouTubeService(VideoDownloader):
    """YouTube-specific video download service"""

    def get_video_info(self, url: str) -> Dict:
        """Get YouTube video metadata without downloading"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
            'extract_flat': False,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            return {
                'title': info.get('title', 'video'),
                'duration': info.get('duration'),
                'thumbnail': info.get('thumbnail'),
                'uploader': info.get('uploader'),
                'upload_date': info.get('upload_date'),
                'description': info.get('description'),
                'view_count': info.get('view_count'),
            }

    def get_video_formats(self, url: str) -> List[Dict]:
        """Get available formats for a YouTube video"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = []

            for f in info.get('formats', []):
                if f.get('ext') == 'mp4' and f.get('vcodec') != 'none':
                    formats.append({
                        'format_id': f.get('format_id'),
                        'resolution': f"{f.get('width')}x{f.get('height')}" if f.get('height') else 'unknown',
                        'height': f.get('height', 0),
                        'fps': f.get('fps'),
                        'filesize': f.get('filesize'),
                    })

            return sorted(formats, key=lambda x: x['height'], reverse=True)

    def download_video(self, url: str, format: str = 'best', audio_only: bool = False) -> Tuple[List[str], str]:
        """Download a single YouTube video"""
        # Get video info first
        info = self.get_video_info(url)
        title = info['title']

        # Configure yt-dlp options
        if audio_only:
            ydl_opts = {
                'format': 'bestaudio/best',
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192',
                }],
                'quiet': True,
            }
            output_path = self.generate_filename(title, extension='mp3')
        else:
            format_selector = self._get_format_selector(format)
            ydl_opts = {
                'format': format_selector,
                'quiet': True,
            }
            output_path = self.generate_filename(title, extension='mp4')

        ydl_opts['outtmpl'] = str(output_path)

        # Download the video
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        return [output_path.name], title

    def download_playlist(self, url: str, max_videos: int = None, format: str = 'best') -> Tuple[List[str], str]:
        """Download YouTube playlist"""
        format_selector = self._get_format_selector(format)

        ydl_opts = {
            'quiet': True,
            'skip_download': False,
            'format': format_selector,
            'outtmpl': str(self.photos_dir / '%(title)s_%(id)s.%(ext)s'),
        }

        if max_videos:
            ydl_opts['playlistend'] = max_videos

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            playlist_title = info.get('title', 'playlist')

            # Get list of downloaded files
            downloaded_files = []
            if info.get('_type') == 'playlist' and 'entries' in info:
                for entry in info['entries']:
                    if entry:
                        filename = ydl.prepare_filename(entry)
                        downloaded_files.append(Path(filename).name)

            return downloaded_files, playlist_title

    def _get_format_selector(self, format: str) -> str:
        """Convert format string to yt-dlp format selector"""
        format_map = {
            'best': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            '2160p': 'bestvideo[height<=2160][ext=mp4]+bestaudio[ext=m4a]/best[height<=2160]',
            '1440p': 'bestvideo[height<=1440][ext=mp4]+bestaudio[ext=m4a]/best[height<=1440]',
            '1080p': 'bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]',
            '720p': 'bestvideo[height<=720][ext=mp4]+bestaudio[ext=m4a]/best[height<=720]',
            '480p': 'bestvideo[height<=480][ext=mp4]+bestaudio[ext=m4a]/best[height<=480]',
            '360p': 'bestvideo[height<=360][ext=mp4]+bestaudio[ext=m4a]/best[height<=360]',
        }
        return format_map.get(format, format_map['best'])
