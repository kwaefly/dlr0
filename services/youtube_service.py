import yt_dlp
import logging
from typing import List, Dict, Tuple, Optional
from pathlib import Path
from .video_downloader import VideoDownloader

logger = logging.getLogger('dlr0.youtube')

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

    def download_video(self, url: str, format: str = 'best', audio_only: bool = False) -> Tuple[List[str], str, Optional[Dict], Optional[Dict]]:
        """
        Download a single YouTube video with quality tracking

        Returns:
            Tuple of (filenames, title, quality_metrics, source_info)
        """
        logger.info(f"{'='*80}")
        logger.info(f"Starting YouTube download: {url}")
        logger.info(f"Requested format: {format}, Audio only: {audio_only}")

        # Get detailed source info using yt-dlp
        source_quality = self._get_source_quality(url, format, audio_only)

        # Get video info first
        info = self.get_video_info(url)
        title = info['title']
        logger.info(f"Video title: {title}")
        logger.info(f"Duration: {info.get('duration')}s, Uploader: {info.get('uploader')}")

        # Log source quality details
        if source_quality and not audio_only:
            logger.info(f"SOURCE QUALITY (what we're downloading):")
            logger.info(f"  Resolution: {source_quality.get('resolution')}")
            logger.info(f"  Video Codec: {source_quality.get('vcodec')}")
            logger.info(f"  FPS: {source_quality.get('fps')}")
            logger.info(f"  Video Bitrate: {source_quality.get('vbr'):.2f} Mbps" if source_quality.get('vbr') else "  Video Bitrate: Unknown")
            logger.info(f"  Audio Codec: {source_quality.get('acodec')}")
            logger.info(f"  Audio Bitrate: {source_quality.get('abr'):.2f} kbps" if source_quality.get('abr') else "  Audio Bitrate: Unknown")
            logger.info(f"  Estimated Size: {source_quality.get('filesize_mb'):.2f} MB" if source_quality.get('filesize_mb') else "  Estimated Size: Unknown")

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
            logger.info(f"Downloading audio only (MP3)")
        else:
            format_selector = self._get_format_selector(format)
            ydl_opts = {
                'format': format_selector,
                'quiet': True,
                # Force stream copy (no re-encoding) when merging video+audio
                'postprocessor_args': {
                    'ffmpeg': ['-c', 'copy']
                },
                'merge_output_format': 'mp4',
            }
            output_path = self.generate_filename(title, extension='mp4')
            logger.info(f"Downloading video with format selector: {format_selector}")
            logger.info(f"Using stream copy mode (no re-encoding)")

        ydl_opts['outtmpl'] = str(output_path)
        logger.info(f"Output path: {output_path}")

        # Download the video
        logger.info("Starting download...")
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        logger.info("Download completed!")

        # Analyze and compare quality (universal method)
        quality_metrics = self.analyze_and_compare_quality(
            file_path=output_path,
            url=url,
            format_selector=format_selector if not audio_only else 'bestaudio/best'
        )

        # Store source info for comparison
        source_info = {
            'requested_format': format,
            'best_available': available_formats[0] if available_formats else None,
            'audio_only': audio_only
        }

        logger.info(f"{'='*80}")

        return [output_path.name], title, quality_metrics, source_info

    def download_playlist(self, url: str, max_videos: int = None, format: str = 'best') -> Tuple[List[str], str, List[Dict]]:
        """
        Download YouTube playlist with quality tracking

        Returns:
            Tuple of (filenames, playlist_title, quality_metrics_list)
        """
        logger.info(f"{'='*80}")
        logger.info(f"Starting YouTube playlist download: {url}")
        logger.info(f"Requested format: {format}, Max videos: {max_videos or 'all'}")

        format_selector = self._get_format_selector(format)

        ydl_opts = {
            'quiet': True,
            'skip_download': False,
            'format': format_selector,
            'outtmpl': str(self.photos_dir / '%(title)s_%(id)s.%(ext)s'),
            # Force stream copy (no re-encoding) when merging video+audio
            'postprocessor_args': {
                'ffmpeg': ['-c', 'copy']
            },
            'merge_output_format': 'mp4',
        }

        if max_videos:
            ydl_opts['playlistend'] = max_videos

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            playlist_title = info.get('title', 'playlist')
            logger.info(f"Playlist: {playlist_title}")

            # Get list of downloaded files
            downloaded_files = []
            quality_metrics_list = []

            if info.get('_type') == 'playlist' and 'entries' in info:
                total_entries = len([e for e in info['entries'] if e])
                logger.info(f"Processing {total_entries} videos...")

                for idx, entry in enumerate(info['entries'], 1):
                    if entry:
                        filename = ydl.prepare_filename(entry)
                        file_path = Path(filename)
                        downloaded_files.append(file_path.name)

                        logger.info(f"Analyzing video {idx}/{total_entries}: {file_path.name}")
                        # Use universal quality analysis
                        metrics = self.analyze_and_compare_quality(
                            file_path=file_path,
                            url=entry.get('webpage_url') if entry else None,
                            format_selector=format_selector
                        )
                        if metrics:
                            quality_metrics_list.append(metrics)

            logger.info(f"Playlist download completed: {len(downloaded_files)} videos")
            logger.info(f"{'='*80}")

            return downloaded_files, playlist_title, quality_metrics_list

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

    def download_clip(self, url: str, start_time: float, end_time: float,
                     padding: float = 5.0, format: str = 'best') -> Tuple[str, str, Optional[Dict]]:
        """
        Download a specific clip from a YouTube video using ffmpeg

        Args:
            url: YouTube video URL
            start_time: Start time in seconds
            end_time: End time in seconds
            padding: Seconds to add before/after (default 5s)
            format: Video quality

        Returns:
            Tuple of (filename, title, quality_metrics)
        """
        import subprocess
        from pathlib import Path
        import tempfile

        logger.info(f"{'='*80}")
        logger.info(f"Starting YouTube clip download: {url}")
        logger.info(f"Clip range: {start_time:.2f}s → {end_time:.2f}s (padding: {padding}s)")

        # Apply padding
        clip_start = max(0, start_time - padding)
        clip_end = end_time + padding
        clip_duration = clip_end - clip_start

        logger.info(f"With padding: {clip_start:.2f}s → {clip_end:.2f}s (duration: {clip_duration:.2f}s)")

        # Get video info
        info = self.get_video_info(url)
        title = info['title']

        # Sanitize title for filename
        safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).strip()
        safe_title = safe_title[:50]  # Limit length

        # Format timecodes for filename
        def format_timecode(seconds):
            h = int(seconds // 3600)
            m = int((seconds % 3600) // 60)
            s = int(seconds % 60)
            return f"{h:02d}-{m:02d}-{s:02d}"

        start_tc = format_timecode(clip_start)
        end_tc = format_timecode(clip_end)

        # Generate output filename
        output_filename = f"{safe_title}_clip_{start_tc}_{end_tc}.mp4"
        output_path = self.photos_dir / output_filename

        logger.info(f"Output: {output_path}")

        # Download full video then clip it (simplest approach)
        format_selector = self._get_format_selector(format)

        try:
            # Step 1: Download full video directly to final location
            full_video_path = self.photos_dir / f"temp_full_{output_filename}"

            logger.info(f"Step 1: Downloading full video...")
            ydl_opts = {
                'format': format_selector,
                'quiet': True,
                'outtmpl': str(full_video_path),
                'postprocessor_args': {
                    'ffmpeg': ['-c', 'copy']
                },
                'merge_output_format': 'mp4',
                'http_headers': {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-us,en;q=0.5',
                    'Sec-Fetch-Mode': 'navigate',
                }
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])

            logger.info(f"Step 2: Extracting clip with ffmpeg...")

            # Step 2: Extract the clip
            ffmpeg_cmd = [
                'ffmpeg',
                '-ss', str(clip_start),
                '-i', str(full_video_path),
                '-t', str(clip_duration),
                '-c', 'copy',
                '-avoid_negative_ts', 'make_zero',
                '-y',
                str(output_path)
            ]

            result = subprocess.run(
                ffmpeg_cmd,
                capture_output=True,
                text=True
            )

            if result.returncode != 0:
                logger.error(f"ffmpeg stderr: {result.stderr}")
                raise Exception(f"ffmpeg failed with code {result.returncode}")

            # Clean up full video
            if full_video_path.exists():
                full_video_path.unlink()
                logger.info("Cleaned up full video file")

            logger.info("Clip extraction completed!")

            # Analyze quality
            quality_metrics = self.analyze_and_compare_quality(
                file_path=output_path,
                url=url,
                format_selector=format_selector
            )

            logger.info(f"{'='*80}")

            return output_filename, title, quality_metrics

        except Exception as e:
            logger.error(f"Clip download failed: {e}", exc_info=True)
            raise
