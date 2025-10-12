import subprocess
import json
import logging
from pathlib import Path
from typing import Dict, Optional

logger = logging.getLogger('dlr0.quality')

class QualityDetector:
    """Detect and compare video quality metrics using ffprobe"""

    @staticmethod
    def get_video_quality_metrics(file_path: Path) -> Optional[Dict]:
        """
        Extract detailed quality metrics from a video file using ffprobe

        Returns:
            Dict with quality metrics including resolution, bitrate, codec, fps, file size
        """
        if not file_path.exists():
            logger.error(f"File not found: {file_path}")
            return None

        try:
            # Get file size
            file_size_bytes = file_path.stat().st_size
            file_size_mb = file_size_bytes / (1024 * 1024)

            # Run ffprobe to get video stream information
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_format',
                '-show_streams',
                str(file_path)
            ]

            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            data = json.loads(result.stdout)

            # Extract video stream info
            video_stream = next((s for s in data.get('streams', []) if s['codec_type'] == 'video'), None)
            audio_stream = next((s for s in data.get('streams', []) if s['codec_type'] == 'audio'), None)
            format_info = data.get('format', {})

            if not video_stream:
                logger.warning(f"No video stream found in {file_path}")
                return None

            # Calculate bitrate (prefer stream bitrate, fallback to format bitrate)
            bitrate_bps = None
            if 'bit_rate' in video_stream:
                bitrate_bps = int(video_stream['bit_rate'])
            elif 'bit_rate' in format_info:
                bitrate_bps = int(format_info['bit_rate'])

            bitrate_kbps = bitrate_bps / 1000 if bitrate_bps else None
            bitrate_mbps = bitrate_bps / 1000000 if bitrate_bps else None

            # Extract FPS
            fps = None
            if 'r_frame_rate' in video_stream:
                try:
                    num, den = map(int, video_stream['r_frame_rate'].split('/'))
                    fps = round(num / den, 2) if den != 0 else None
                except:
                    fps = None

            # Extract duration
            duration = float(format_info.get('duration', 0))

            metrics = {
                'file_path': str(file_path),
                'file_name': file_path.name,
                'file_size_bytes': file_size_bytes,
                'file_size_mb': round(file_size_mb, 2),
                'duration_seconds': round(duration, 2),
                'resolution': f"{video_stream.get('width')}x{video_stream.get('height')}",
                'width': video_stream.get('width'),
                'height': video_stream.get('height'),
                'video_codec': video_stream.get('codec_name'),
                'video_codec_long': video_stream.get('codec_long_name'),
                'pixel_format': video_stream.get('pix_fmt'),
                'fps': fps,
                'bitrate_kbps': round(bitrate_kbps, 2) if bitrate_kbps else None,
                'bitrate_mbps': round(bitrate_mbps, 2) if bitrate_mbps else None,
                'audio_codec': audio_stream.get('codec_name') if audio_stream else None,
                'audio_bitrate_kbps': round(int(audio_stream.get('bit_rate', 0)) / 1000, 2) if audio_stream and 'bit_rate' in audio_stream else None,
                'audio_sample_rate': audio_stream.get('sample_rate') if audio_stream else None,
                'container_format': format_info.get('format_name'),
            }

            logger.debug(f"Quality metrics extracted for {file_path.name}: {metrics}")
            return metrics

        except subprocess.CalledProcessError as e:
            logger.error(f"ffprobe failed for {file_path}: {e.stderr}")
            return None
        except Exception as e:
            logger.error(f"Error extracting quality metrics from {file_path}: {str(e)}")
            return None

    @staticmethod
    def compare_quality(source_metrics: Dict, output_metrics: Dict) -> Dict:
        """
        Compare source and output quality metrics to detect degradation

        Returns:
            Dict with comparison results and degradation warnings
        """
        comparison = {
            'has_degradation': False,
            'warnings': [],
            'changes': {}
        }

        if not source_metrics or not output_metrics:
            comparison['warnings'].append("Unable to compare - missing metrics")
            return comparison

        # Compare resolution
        if source_metrics.get('height') and output_metrics.get('height'):
            if output_metrics['height'] < source_metrics['height']:
                comparison['has_degradation'] = True
                comparison['warnings'].append(
                    f"Resolution downscaled: {source_metrics['resolution']} → {output_metrics['resolution']}"
                )
            comparison['changes']['resolution'] = {
                'source': source_metrics['resolution'],
                'output': output_metrics['resolution']
            }

        # Compare bitrate
        if source_metrics.get('bitrate_mbps') and output_metrics.get('bitrate_mbps'):
            bitrate_ratio = output_metrics['bitrate_mbps'] / source_metrics['bitrate_mbps']
            if bitrate_ratio < 0.8:  # More than 20% reduction
                comparison['has_degradation'] = True
                comparison['warnings'].append(
                    f"Bitrate reduced significantly: {source_metrics['bitrate_mbps']:.2f} Mbps → {output_metrics['bitrate_mbps']:.2f} Mbps ({bitrate_ratio*100:.1f}%)"
                )
            comparison['changes']['bitrate_mbps'] = {
                'source': source_metrics['bitrate_mbps'],
                'output': output_metrics['bitrate_mbps'],
                'ratio': round(bitrate_ratio, 3)
            }

        # Compare codecs (normalize codec names to avoid false positives)
        source_codec = source_metrics.get('video_codec', '').lower()
        output_codec = output_metrics.get('video_codec', '').lower()

        # Normalize AV1 codec names (av01.x.x.x and av1 are the same)
        if source_codec.startswith('av01'):
            source_codec = 'av1'
        if output_codec.startswith('av01'):
            output_codec = 'av1'

        # Only flag as degradation if codecs are actually different
        if source_codec != output_codec and source_codec and output_codec:
            comparison['has_degradation'] = True
            comparison['warnings'].append(
                f"Codec changed: {source_metrics['video_codec']} → {output_metrics['video_codec']}"
            )
            comparison['changes']['codec'] = {
                'source': source_metrics['video_codec'],
                'output': output_metrics['video_codec']
            }

        # Compare file size
        if source_metrics.get('file_size_mb') and output_metrics.get('file_size_mb'):
            size_ratio = output_metrics['file_size_mb'] / source_metrics['file_size_mb']
            comparison['changes']['file_size_mb'] = {
                'source': source_metrics['file_size_mb'],
                'output': output_metrics['file_size_mb'],
                'ratio': round(size_ratio, 3)
            }

        # Compare FPS (allow for minor differences due to NTSC vs true fps)
        if source_metrics.get('fps') and output_metrics.get('fps'):
            fps_diff = abs(source_metrics['fps'] - output_metrics['fps'])
            fps_ratio = output_metrics['fps'] / source_metrics['fps'] if source_metrics['fps'] > 0 else 1

            # Only flag if FPS drops by more than 5% (ignoring 24 vs 23.976 differences)
            if fps_ratio < 0.95:
                comparison['has_degradation'] = True
                comparison['warnings'].append(
                    f"Frame rate reduced: {source_metrics['fps']} → {output_metrics['fps']} fps"
                )
            comparison['changes']['fps'] = {
                'source': source_metrics['fps'],
                'output': output_metrics['fps']
            }

        logger.info(f"Quality comparison: {'DEGRADATION DETECTED' if comparison['has_degradation'] else 'No significant degradation'}")
        for warning in comparison['warnings']:
            logger.warning(f"  ⚠️  {warning}")

        return comparison

    @staticmethod
    def log_quality_summary(metrics: Dict, label: str = "Video"):
        """Log a formatted summary of quality metrics"""
        if not metrics:
            logger.warning(f"{label}: No quality metrics available")
            return

        logger.info(f"{'='*60}")
        logger.info(f"{label} Quality Metrics:")
        logger.info(f"  File: {metrics.get('file_name')}")
        logger.info(f"  Size: {metrics.get('file_size_mb')} MB ({metrics.get('file_size_bytes'):,} bytes)")
        logger.info(f"  Duration: {metrics.get('duration_seconds')}s")
        logger.info(f"  Resolution: {metrics.get('resolution')} @ {metrics.get('fps')} fps")
        logger.info(f"  Video Codec: {metrics.get('video_codec')} ({metrics.get('video_codec_long')})")
        logger.info(f"  Pixel Format: {metrics.get('pixel_format')}")
        if metrics.get('bitrate_mbps'):
            logger.info(f"  Bitrate: {metrics.get('bitrate_mbps')} Mbps ({metrics.get('bitrate_kbps')} kbps)")
        if metrics.get('audio_codec'):
            logger.info(f"  Audio: {metrics.get('audio_codec')} @ {metrics.get('audio_bitrate_kbps')} kbps")
        logger.info(f"  Container: {metrics.get('container_format')}")
        logger.info(f"{'='*60}")
