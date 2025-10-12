import subprocess
import yt_dlp
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from utils.quality_detector import QualityDetector

logger = logging.getLogger('dlr0.downloader')

class VideoDownloader:
    """Base video downloader service with common functionality"""

    def __init__(self, photos_dir: Path = None):
        """Initialize downloader with photos directory"""
        if photos_dir is None:
            self.photos_dir = Path.home() / "Pictures" / "Downloaded Videos"
        else:
            self.photos_dir = photos_dir

        self.photos_dir.mkdir(parents=True, exist_ok=True)
        self.quality_detector = QualityDetector()
        logger.info(f"VideoDownloader initialized. Output directory: {self.photos_dir}")

    def get_video_info(self, url: str) -> Dict:
        """Get video metadata using yt-dlp (common for all platforms)"""
        logger.info(f"Fetching video info for: {url}")
        ydl_opts = {
            'quiet': True,
            'skip_download': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            video_info = {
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
            logger.debug(f"Video info retrieved: {video_info.get('title')} by {video_info.get('uploader')}")
            return video_info

    def get_video_formats(self, url: str) -> List[Dict]:
        """Get available formats using yt-dlp (common for all platforms)"""
        logger.info(f"Fetching available formats for: {url}")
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
            sorted_formats = sorted(formats, key=lambda x: (x['height'], x.get('tbr', 0)), reverse=True)
            logger.info(f"Found {len(sorted_formats)} video formats. Best: {sorted_formats[0]['resolution'] if sorted_formats else 'none'}")
            return sorted_formats

    def download_with_ffmpeg(self, video_url: str, output_path: str) -> None:
        """Download video using ffmpeg with stream copy"""
        import time

        logger.info(f"Starting ffmpeg download to: {output_path}")
        cmd = [
            "/Users/rmgserver/bin/ffmpeg",
            "-i", video_url,
            "-c", "copy",
            "-y",  # Overwrite output file if exists
            output_path
        ]
        logger.debug(f"ffmpeg command: {' '.join(cmd)}")

        # Time the download
        start_time = time.time()
        subprocess.run(cmd, check=True, capture_output=True)
        download_time = time.time() - start_time

        # Get file size
        from pathlib import Path
        file_size_mb = Path(output_path).stat().st_size / (1024 * 1024)
        download_speed_mbps = (file_size_mb * 8) / download_time if download_time > 0 else 0

        logger.info(f"ffmpeg download completed: {output_path}")
        logger.info(f"Download time: {download_time:.2f}s, Size: {file_size_mb:.2f} MB, Speed: {download_speed_mbps:.2f} Mbps")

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

    def get_source_quality_from_url(self, url: str, format_selector: str = 'best') -> Optional[Dict]:
        """
        Get source quality info from any platform using yt-dlp

        Args:
            url: Video URL from any platform
            format_selector: yt-dlp format selector string

        Returns:
            Dict with source quality information
        """
        try:
            ydl_opts = {
                'format': format_selector,
                'quiet': True,
                'skip_download': True,
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                # Get the format that will actually be downloaded
                source_info = {}

                if 'requested_formats' in info:
                    # Video + audio separate (common for YouTube)
                    video_format = next((f for f in info['requested_formats'] if f.get('vcodec') != 'none'), None)
                    audio_format = next((f for f in info['requested_formats'] if f.get('acodec') != 'none'), None)

                    if video_format:
                        vbr = video_format.get('vbr') or video_format.get('tbr', 0)
                        source_info = {
                            'resolution': f"{video_format.get('width')}x{video_format.get('height')}" if video_format.get('height') else 'unknown',
                            'width': video_format.get('width'),
                            'height': video_format.get('height'),
                            'fps': video_format.get('fps'),
                            'vcodec': video_format.get('vcodec'),
                            'vbr_mbps': vbr / 1000 if vbr else None,
                        }

                    if audio_format:
                        source_info['acodec'] = audio_format.get('acodec')
                        source_info['abr_kbps'] = audio_format.get('abr')
                else:
                    # Single unified format (common for Twitter, TikTok, Instagram)
                    vbr = info.get('vbr') or info.get('tbr', 0)
                    abr = info.get('abr', 0)

                    source_info = {
                        'resolution': f"{info.get('width')}x{info.get('height')}" if info.get('height') else 'unknown',
                        'width': info.get('width'),
                        'height': info.get('height'),
                        'fps': info.get('fps'),
                        'vcodec': info.get('vcodec'),
                        'acodec': info.get('acodec'),
                        'vbr_mbps': vbr / 1000 if vbr else None,
                        'abr_kbps': abr,
                        'filesize_mb': info.get('filesize') / (1024 * 1024) if info.get('filesize') else None,
                    }

                logger.debug(f"Source quality extracted: {source_info}")
                return source_info

        except Exception as e:
            logger.warning(f"Could not get source quality info: {e}")
            return None

    def analyze_and_compare_quality(self, file_path: Path, url: str = None, format_selector: str = 'best') -> Optional[Dict]:
        """
        Universal quality analysis that works for ALL platforms

        Analyzes downloaded file, optionally compares to source, and logs everything

        Args:
            file_path: Path to downloaded file
            url: Original URL (for source quality comparison)
            format_selector: Format that was requested

        Returns:
            Output quality metrics
        """
        logger.info(f"{'='*80}")
        logger.info(f"QUALITY ANALYSIS: {file_path.name}")
        logger.info(f"{'='*80}")

        if not file_path.exists():
            logger.error(f"Downloaded file not found: {file_path}")
            return None

        # Get source quality if URL provided
        source_quality = None
        if url:
            logger.info("Extracting SOURCE quality info from platform...")
            source_quality = self.get_source_quality_from_url(url, format_selector)

            if source_quality:
                logger.info(f"SOURCE QUALITY (what platform provided):")
                logger.info(f"  Resolution: {source_quality.get('resolution')}")
                logger.info(f"  Dimensions: {source_quality.get('width')}x{source_quality.get('height')}")
                logger.info(f"  FPS: {source_quality.get('fps')}")
                logger.info(f"  Video Codec: {source_quality.get('vcodec')}")
                logger.info(f"  Video Bitrate: {source_quality.get('vbr_mbps'):.2f} Mbps" if source_quality.get('vbr_mbps') else "  Video Bitrate: Unknown")
                logger.info(f"  Audio Codec: {source_quality.get('acodec')}")
                logger.info(f"  Audio Bitrate: {source_quality.get('abr_kbps'):.0f} kbps" if source_quality.get('abr_kbps') else "  Audio Bitrate: Unknown")
                if source_quality.get('filesize_mb'):
                    logger.info(f"  Expected Size: {source_quality.get('filesize_mb'):.2f} MB")
            else:
                logger.warning("Could not extract source quality info from platform")

        # Get output quality using ffprobe
        logger.info("")
        logger.info("Analyzing OUTPUT file with ffprobe...")
        output_quality = self.quality_detector.get_video_quality_metrics(file_path)

        if output_quality:
            logger.info(f"OUTPUT FILE (downloaded to disk):")
            logger.info(f"  File Name: {output_quality['file_name']}")
            logger.info(f"  File Path: {file_path}")
            logger.info(f"  File Size: {output_quality['file_size_mb']:.2f} MB ({output_quality['file_size_bytes']:,} bytes)")
            logger.info(f"  Duration: {output_quality.get('duration_seconds'):.2f}s" if output_quality.get('duration_seconds') else "  Duration: Unknown")
            logger.info(f"  Resolution: {output_quality['resolution']}")
            logger.info(f"  Dimensions: {output_quality.get('width')}x{output_quality.get('height')}")
            logger.info(f"  FPS: {output_quality.get('fps'):.2f}" if output_quality.get('fps') else "  FPS: Unknown")
            logger.info(f"  Video Codec: {output_quality.get('video_codec')} ({output_quality.get('video_codec_long')})")
            logger.info(f"  Pixel Format: {output_quality.get('pixel_format')}")
            logger.info(f"  Video Bitrate: {output_quality.get('bitrate_mbps'):.2f} Mbps ({output_quality.get('bitrate_kbps'):.0f} kbps)" if output_quality.get('bitrate_mbps') else "  Video Bitrate: Unknown")
            logger.info(f"  Audio Codec: {output_quality.get('audio_codec')}")
            logger.info(f"  Audio Bitrate: {output_quality.get('audio_bitrate_kbps'):.0f} kbps" if output_quality.get('audio_bitrate_kbps') else "  Audio Bitrate: Unknown")
            logger.info(f"  Container Format: {output_quality.get('container_format')}")

            # Calculate bits per pixel if we have the info
            if output_quality.get('bitrate_kbps') and output_quality.get('width') and output_quality.get('height') and output_quality.get('fps'):
                pixels_per_second = output_quality['width'] * output_quality['height'] * output_quality['fps']
                bits_per_pixel = (output_quality['bitrate_kbps'] * 1000) / pixels_per_second if pixels_per_second > 0 else 0
                logger.info(f"  Bits per Pixel: {bits_per_pixel:.4f}")
        else:
            logger.warning(f"Could not analyze output quality for {file_path.name}")

        # Compare if we have both
        if source_quality and output_quality:
            logger.info("")
            logger.info("QUALITY COMPARISON:")

            # Create comparable source metrics for comparison
            source_metrics_comparable = {
                'resolution': source_quality.get('resolution'),
                'height': source_quality.get('height'),
                'width': source_quality.get('width'),
                'fps': source_quality.get('fps'),
                'video_codec': source_quality.get('vcodec'),
                'bitrate_mbps': source_quality.get('vbr_mbps'),
            }

            comparison = self.quality_detector.compare_quality(source_metrics_comparable, output_quality)

            if comparison.get('has_degradation'):
                logger.warning("⚠️  QUALITY DEGRADATION DETECTED:")
                for warning in comparison.get('warnings', []):
                    logger.warning(f"  • {warning}")
            else:
                logger.info("✓ No significant quality degradation detected")

            if comparison.get('changes'):
                logger.info("Changes summary:")
                for key, change in comparison.get('changes', {}).items():
                    logger.info(f"  {key}: {change}")

        logger.info(f"{'='*80}")

        return output_quality
