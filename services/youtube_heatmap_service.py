"""
YouTube Heatmap Analysis Service

Extracts and analyzes YouTube "most replayed" heatmap data to identify
peak moments for clipping with captions.
"""

import yt_dlp
import logging
import statistics
from typing import List, Dict, Any, Tuple, Optional, Union

logger = logging.getLogger('dlr0.youtube_heatmap')


class YouTubeHeatmapService:
    """Service for analyzing YouTube video heatmaps and identifying peak moments"""

    @staticmethod
    def fmt_hhmmss(seconds: float) -> str:
        """Convert seconds to zero-padded HH:MM:SS string"""
        try:
            seconds = int(round(float(seconds)))
            h = seconds // 3600
            m = (seconds % 3600) // 60
            s = seconds % 60
            return f"{h:02d}:{m:02d}:{s:02d}"
        except Exception as e:
            logger.warning(f"fmt_hhmmss failed for {seconds}: {e}")
            return "00:00:00"

    @staticmethod
    def parse_hhmmss(hhmmss: str) -> float:
        """Parse HH:MM:SS (or M:SS) to seconds"""
        try:
            parts = [int(x) for x in hhmmss.strip().split(":")]
            if len(parts) == 3:
                h, m, s = parts
            elif len(parts) == 2:
                h, m, s = 0, parts[0], parts[1]
            else:
                h, m, s = 0, 0, parts[0]
            return float(h * 3600 + m * 60 + s)
        except Exception as e:
            logger.warning(f"parse_hhmmss failed for '{hhmmss}': {e}")
            return 0.0

    @staticmethod
    def marker_seconds(m: Dict[str, Any]) -> Tuple[float, float]:
        """
        Extract (start_seconds, end_seconds) from a marker dict.
        Supports multiple formats: ms-based, sec-based, or custom fields.
        """
        try:
            if "startTimeMs" in m or "endTimeMs" in m:
                s = float(m.get("startTimeMs", 0)) / 1000.0
                e = float(m.get("endTimeMs", 0)) / 1000.0
                return s, e
            if "startTimeSeconds" in m or "endTimeSeconds" in m:
                s = float(m.get("startTimeSeconds", 0))
                e = float(m.get("endTimeSeconds", 0))
                return s, e
            if "start_time" in m or "end_time" in m:
                s = float(m.get("start_time", 0))
                e = float(m.get("end_time", 0))
                return s, e
        except Exception as e:
            logger.warning(f"marker_seconds parse failed on {m}: {e}")
        return 0.0, 0.0

    @staticmethod
    def extract_heatmap_blob(info: Dict[str, Any]) -> Union[Dict[str, Any], List[Dict[str, Any]]]:
        """
        Extract raw heatmap blob from yt-dlp info.
        Returns dict with 'heatMarkers', list of markers, or empty dict.
        """
        # Direct key
        hm = info.get("heatmap")
        if hm:
            return hm

        # Try nested paths
        try:
            po = info.get("playerOverlays") or info.get("player_overlays") or {}
            por = po.get("playerOverlayRenderer", {})

            # Variant A: decorated player bar
            decorated = (por.get("decoratedPlayerBarRenderer") or {}).get("decoratedPlayerBarRenderer", {})
            mpr = (decorated.get("playerBar") or {}).get("multiMarkersPlayerBarRenderer", {})
            if isinstance(mpr, dict) and "markersMap" in mpr:
                for mm in mpr.get("markersMap", []):
                    candidate = (mm.get("value") or {}).get("heatmap")
                    if candidate:
                        return candidate

            # Variant B: direct heatmapRenderer
            overlay = por.get("overlay") or por
            hmr = overlay.get("heatmapRenderer") or {}
            if isinstance(hmr, dict) and ("heatMarkers" in hmr or "markers" in hmr):
                return hmr
        except Exception as e:
            logger.warning(f"extract_heatmap_blob fallbacks failed: {e}")

        return {}

    @staticmethod
    def get_markers(heatmap_blob: Union[Dict[str, Any], List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Normalize heatmap blob into a list of marker dicts"""
        try:
            if isinstance(heatmap_blob, list):
                logger.debug("Heatmap blob is a list; using directly")
                return [m for m in heatmap_blob if isinstance(m, dict)]

            if isinstance(heatmap_blob, dict):
                if isinstance(heatmap_blob.get("heatMarkers"), list):
                    return [m for m in heatmap_blob["heatMarkers"] if isinstance(m, dict)]
                if isinstance(heatmap_blob.get("markers"), list):
                    return [m for m in heatmap_blob["markers"] if isinstance(m, dict)]

            logger.debug("Heatmap blob type not recognized")
            return []
        except Exception as e:
            logger.error(f"get_markers failed: {e}")
            return []

    def normalize_markers(self, markers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Normalize markers to start at 0, extract intensity, and add HH:MM:SS fields
        """
        try:
            if not markers:
                return []

            parsed = []
            for m in markers:
                s, e = self.marker_seconds(m)
                intensity = float(m.get("intensityScoreNormalized", m.get("value", 0.0)))
                parsed.append({
                    "start_seconds": s,
                    "end_seconds": e,
                    "intensity": intensity,
                    "original": m
                })

            # Find minimum start time
            min_start = min(p["start_seconds"] for p in parsed)

            # Normalize to zero
            normalized = []
            for p in parsed:
                s0 = max(0.0, p["start_seconds"] - min_start)
                e0 = max(0.0, p["end_seconds"] - min_start)
                normalized.append({
                    "start_seconds": s0,
                    "end_seconds": e0,
                    "start_hhmmss": self.fmt_hhmmss(s0),
                    "end_hhmmss": self.fmt_hhmmss(e0),
                    "intensity": p["intensity"]
                })

            return normalized
        except Exception as e:
            logger.error(f"normalize_markers failed: {e}")
            return []

    def calculate_baseline(self, markers: List[Dict[str, Any]]) -> Dict[str, float]:
        """
        Calculate baseline statistics for intensity values
        """
        try:
            if not markers:
                return {"mean": 0.0, "median": 0.0, "std_dev": 0.0}

            intensities = [m["intensity"] for m in markers]

            mean = statistics.mean(intensities)
            median = statistics.median(intensities)
            std_dev = statistics.stdev(intensities) if len(intensities) > 1 else 0.0

            return {
                "mean": mean,
                "median": median,
                "std_dev": std_dev,
                "min": min(intensities),
                "max": max(intensities)
            }
        except Exception as e:
            logger.error(f"calculate_baseline failed: {e}")
            return {"mean": 0.0, "median": 0.0, "std_dev": 0.0, "min": 0.0, "max": 0.0}

    def detect_peaks(self, markers: List[Dict[str, Any]], baseline: Dict[str, float]) -> List[Dict[str, Any]]:
        """
        Detect peak segments where intensity >= 2x baseline mean
        Returns peaks with in/out timecodes from first second above baseline
        """
        try:
            if not markers or not baseline:
                return []

            threshold = baseline["mean"] * 2.0
            baseline_threshold = baseline["mean"]

            logger.info(f"Peak detection - Baseline mean: {baseline['mean']:.6f}, 2x threshold: {threshold:.6f}")

            peaks = []
            in_peak = False
            current_peak_start = None
            current_peak_end = None
            current_peak_max_intensity = 0.0
            first_above_baseline_start = None

            for i, marker in enumerate(markers):
                intensity = marker["intensity"]

                if intensity >= threshold:
                    if not in_peak:
                        # Start of new peak - find where we first crossed baseline
                        first_above_baseline_start = marker["start_seconds"]

                        # Look backwards to find where we first exceeded baseline
                        for j in range(i - 1, -1, -1):
                            if markers[j]["intensity"] > baseline_threshold:
                                first_above_baseline_start = markers[j]["start_seconds"]
                            else:
                                break

                        in_peak = True
                        current_peak_start = first_above_baseline_start
                        current_peak_max_intensity = intensity

                    current_peak_end = marker["end_seconds"]
                    current_peak_max_intensity = max(current_peak_max_intensity, intensity)

                elif in_peak:
                    # End of peak - extend to last point above baseline
                    extend_end = current_peak_end
                    for j in range(i, len(markers)):
                        if markers[j]["intensity"] > baseline_threshold:
                            extend_end = markers[j]["end_seconds"]
                        else:
                            break

                    peaks.append({
                        "in_timecode": self.fmt_hhmmss(current_peak_start),
                        "out_timecode": self.fmt_hhmmss(extend_end),
                        "in_seconds": current_peak_start,
                        "out_seconds": extend_end,
                        "duration": extend_end - current_peak_start,
                        "max_intensity": current_peak_max_intensity,
                        "intensity_vs_baseline": current_peak_max_intensity / baseline["mean"] if baseline["mean"] > 0 else 0
                    })

                    in_peak = False
                    current_peak_start = None
                    current_peak_end = None
                    current_peak_max_intensity = 0.0

            # Handle case where video ends during a peak
            if in_peak and current_peak_start is not None:
                extend_end = current_peak_end
                for j in range(len(markers) - 1, -1, -1):
                    if markers[j]["intensity"] > baseline_threshold:
                        extend_end = markers[j]["end_seconds"]
                        break

                peaks.append({
                    "in_timecode": self.fmt_hhmmss(current_peak_start),
                    "out_timecode": self.fmt_hhmmss(extend_end),
                    "in_seconds": current_peak_start,
                    "out_seconds": extend_end,
                    "duration": extend_end - current_peak_start,
                    "max_intensity": current_peak_max_intensity,
                    "intensity_vs_baseline": current_peak_max_intensity / baseline["mean"] if baseline["mean"] > 0 else 0
                })

            logger.info(f"Detected {len(peaks)} peaks above threshold")
            return peaks

        except Exception as e:
            logger.error(f"detect_peaks failed: {e}")
            return []

    def extract_captions(self, url: str) -> List[Dict[str, Any]]:
        """
        Extract captions/subtitles from YouTube video
        Returns list of caption entries with timecodes
        """
        try:
            ydl_opts = {
                'quiet': True,
                'skip_download': True,
                'writesubtitles': True,
                'writeautomaticsub': True,
                'subtitleslangs': ['en'],
                'subtitlesformat': 'json3',
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                captions = []

                # Try to get subtitles
                subtitles = info.get('subtitles', {})
                automatic_captions = info.get('automatic_captions', {})

                # Prefer manual subtitles, fallback to auto-generated
                subtitle_data = subtitles.get('en') or automatic_captions.get('en')

                if subtitle_data:
                    # Find json3 format
                    for sub_format in subtitle_data:
                        if sub_format.get('ext') == 'json3':
                            # Fetch the subtitle content
                            sub_url = sub_format.get('url')
                            if sub_url:
                                import urllib.request
                                import json

                                with urllib.request.urlopen(sub_url) as response:
                                    sub_content = json.loads(response.read().decode('utf-8'))

                                    # Parse events
                                    for event in sub_content.get('events', []):
                                        start_time = event.get('tStartMs', 0) / 1000.0
                                        duration = event.get('dDurationMs', 0) / 1000.0

                                        # Get text from segs
                                        text_parts = []
                                        for seg in event.get('segs', []):
                                            text_parts.append(seg.get('utf8', ''))

                                        text = ''.join(text_parts).strip()

                                        if text and text != '\n':
                                            captions.append({
                                                'start_seconds': start_time,
                                                'end_seconds': start_time + duration,
                                                'start_hhmmss': self.fmt_hhmmss(start_time),
                                                'end_hhmmss': self.fmt_hhmmss(start_time + duration),
                                                'text': text
                                            })
                            break

                logger.info(f"Extracted {len(captions)} caption entries")
                return captions

        except Exception as e:
            logger.error(f"extract_captions failed: {e}")
            return []

    def match_captions_to_peaks(self, peaks: List[Dict[str, Any]], captions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Match captions to peak segments based on timestamp overlap
        """
        try:
            for peak in peaks:
                peak_start = peak["in_seconds"]
                peak_end = peak["out_seconds"]

                matching_captions = []
                for caption in captions:
                    # Check if caption overlaps with peak
                    if (caption["start_seconds"] <= peak_end and
                        caption["end_seconds"] >= peak_start):
                        matching_captions.append({
                            'timecode': caption['start_hhmmss'],
                            'text': caption['text']
                        })

                peak["captions"] = matching_captions

            return peaks
        except Exception as e:
            logger.error(f"match_captions_to_peaks failed: {e}")
            return peaks

    def analyze_video(self, url: str) -> Dict[str, Any]:
        """
        Complete heatmap analysis of a YouTube video

        Returns:
            - video_info: Basic video metadata
            - markers: Full list of normalized heatmap markers
            - baseline: Statistical baseline metrics
            - peaks: Detected peak segments with in/out timecodes and captions
        """
        logger.info(f"Starting heatmap analysis for: {url}")

        try:
            # Extract video info and heatmap
            ydl_opts = {
                'quiet': True,
                'skip_download': True,
                'http_headers': {'User-Agent': 'Mozilla/5.0'}
            }

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

            # Extract heatmap data
            heatmap_blob = self.extract_heatmap_blob(info)
            markers = self.get_markers(heatmap_blob)

            if not markers:
                logger.warning("No heatmap markers found")
                return {
                    "error": "No heatmap data available for this video",
                    "video_info": {
                        "title": info.get("title", "Unknown"),
                        "url": url,
                        "duration": info.get("duration", 0)
                    }
                }

            # Normalize markers
            normalized_markers = self.normalize_markers(markers)

            # Calculate baseline
            baseline = self.calculate_baseline(normalized_markers)
            logger.info(f"Baseline - Mean: {baseline['mean']:.6f}, Median: {baseline['median']:.6f}, StdDev: {baseline['std_dev']:.6f}")

            # Detect peaks
            peaks = self.detect_peaks(normalized_markers, baseline)

            # Extract captions
            captions = self.extract_captions(url)

            # Match captions to peaks
            if captions:
                peaks = self.match_captions_to_peaks(peaks, captions)

            result = {
                "video_info": {
                    "title": info.get("title", "Unknown"),
                    "url": url,
                    "duration": info.get("duration", 0),
                    "duration_hhmmss": self.fmt_hhmmss(info.get("duration", 0))
                },
                "markers": normalized_markers,
                "baseline": baseline,
                "peaks": peaks,
                "captions_available": len(captions) > 0,
                "total_captions": len(captions)
            }

            logger.info(f"Analysis complete - {len(normalized_markers)} markers, {len(peaks)} peaks, {len(captions)} captions")
            return result

        except Exception as e:
            logger.error(f"analyze_video failed: {e}", exc_info=True)
            return {
                "error": str(e),
                "video_info": {"title": "Error", "url": url}
            }
