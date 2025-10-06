import subprocess
import yt_dlp
from pathlib import Path
from datetime import datetime
from typing import List, Tuple, Dict

class VideoDownloader:
    """Base video downloader service with common functionality"""

    def __init__(self, photos_dir: Path = None):
        """Initialize downloader with photos directory"""
        if photos_dir is None:
            self.photos_dir = Path.home() / "Pictures" / "Downloaded Videos"
        else:
            self.photos_dir = photos_dir

        self.photos_dir.mkdir(parents=True, exist_ok=True)

    def get_video_info(self, url: str) -> Dict:
        """Get video metadata using yt-dlp (common for all platforms)"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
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
                'like_count': info.get('like_count'),
                'comment_count': info.get('comment_count'),
            }

    def get_video_formats(self, url: str) -> List[Dict]:
        """Get available formats using yt-dlp (common for all platforms)"""
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            formats = []

            for f in info.get('formats', []):
                if f.get('vcodec') != 'none':  # Has video
                    # Calculate estimated filesize from bitrate if not available
                    filesize = f.get('filesize') or f.get('filesize_approx')
                    if not filesize and f.get('tbr') and info.get('duration'):
                        # Estimate: bitrate (kbps) * duration (seconds) / 8 = bytes
                        filesize = int((f.get('tbr') * 1000 * info.get('duration')) / 8)

                    formats.append({
                        'format_id': f.get('format_id'),
                        'resolution': f"{f.get('width')}x{f.get('height')}" if f.get('height') else 'unknown',
                        'height': f.get('height', 0),
                        'width': f.get('width', 0),
                        'ext': f.get('ext', 'mp4'),
                        'filesize': filesize,
                        'fps': f.get('fps'),
                        'vcodec': f.get('vcodec', 'unknown'),
                        'tbr': f.get('tbr'),  # Total bitrate in kbps
                    })

            # Sort by resolution (height) descending, then by bitrate
            return sorted(formats, key=lambda x: (x['height'], x.get('tbr', 0)), reverse=True)

    def download_with_ffmpeg(self, video_url: str, output_path: str) -> None:
        """Download video using ffmpeg with stream copy"""
        cmd = [
            "ffmpeg",
            "-i", video_url,
            "-c", "copy",
            "-y",  # Overwrite output file if exists
            output_path
        ]
        subprocess.run(cmd, check=True, capture_output=True)

    def generate_filename(self, title: str, extension: str = "mp4", index: int = None) -> Path:
        """Generate a safe filename with timestamp"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:50].strip()

        if index is not None:
            filename = f"{safe_title}_{timestamp}_{index}.{extension}"
        else:
            filename = f"{safe_title}_{timestamp}.{extension}"

        return self.photos_dir / filename

    def sanitize_title(self, title: str) -> str:
        """Sanitize video title for use in filename"""
        return "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))[:50].strip()
