from fastapi import APIRouter, HTTPException, Form
from models.schemas import (
    YouTubeRequest, YouTubePlaylistRequest, VideoResponse,
    VideoInfo, QualityMetrics, QualityComparison
)
from services.youtube_service import YouTubeService
from services.youtube_heatmap_service import YouTubeHeatmapService
from typing import List, Dict
import logging

logger = logging.getLogger('dlr0.routes.youtube')
router = APIRouter(prefix="/youtube", tags=["YouTube"])
youtube_service = YouTubeService()
heatmap_service = YouTubeHeatmapService()

@router.post("/download", response_model=VideoResponse)
async def download_youtube_video(request: YouTubeRequest):
    """
    Download a single YouTube video with quality tracking

    - **url**: YouTube video URL
    - **format**: Video quality (best, 1080p, 720p, 480p, 360p)
    - **audio_only**: Download audio only as MP3

    Returns quality metrics and degradation warnings if applicable.
    """
    try:
        files, title, quality_metrics, source_info = youtube_service.download_video(
            url=request.url,
            format=request.format,
            audio_only=request.audio_only
        )

        # Convert quality metrics to schema format
        quality_list = [QualityMetrics(**quality_metrics)] if quality_metrics else None

        return VideoResponse(
            message=f"Downloaded: {title}",
            files=files,
            download_path=str(youtube_service.photos_dir),
            quality_metrics=quality_list
        )

    except Exception as e:
        logger.error(f"Error downloading YouTube video: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/download-playlist", response_model=VideoResponse)
async def download_youtube_playlist(request: YouTubePlaylistRequest):
    """
    Download YouTube playlist with quality tracking

    - **url**: YouTube playlist URL
    - **max_videos**: Maximum number of videos to download (optional)
    - **format**: Video quality for all videos

    Returns quality metrics for all downloaded videos.
    """
    try:
        files, playlist_title, quality_metrics_list = youtube_service.download_playlist(
            url=request.url,
            max_videos=request.max_videos,
            format=request.format
        )

        # Convert quality metrics to schema format
        quality_list = [QualityMetrics(**metrics) for metrics in quality_metrics_list] if quality_metrics_list else None

        return VideoResponse(
            message=f"Downloaded {len(files)} videos from: {playlist_title}",
            files=files,
            download_path=str(youtube_service.photos_dir),
            quality_metrics=quality_list
        )

    except Exception as e:
        logger.error(f"Error downloading YouTube playlist: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/info")
async def get_youtube_info(url: str) -> VideoInfo:
    """
    Get YouTube video metadata without downloading

    - **url**: YouTube video URL
    """
    try:
        info = youtube_service.get_video_info(url)
        return VideoInfo(**info)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/formats")
async def get_youtube_formats(url: str) -> List[Dict]:
    """
    Get available formats for a YouTube video

    - **url**: YouTube video URL
    """
    try:
        formats = youtube_service.get_video_formats(url)
        return formats

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/heatmap")
async def get_youtube_heatmap(url: str) -> Dict:
    """
    Analyze YouTube video heatmap to identify most replayed moments

    - **url**: YouTube video URL

    Returns:
        - video_info: Video metadata
        - markers: Full heatmap data points
        - baseline: Statistical baseline (mean, median, std_dev)
        - peaks: Detected peak segments with in/out timecodes and captions
    """
    try:
        logger.info(f"Heatmap analysis requested for: {url}")
        result = heatmap_service.analyze_video(url)

        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error analyzing heatmap: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/download-clip", response_model=VideoResponse)
async def download_youtube_clip(
    url: str = Form(...),
    start_time: float = Form(...),
    end_time: float = Form(...),
    padding: float = Form(5.0),
    format: str = Form('best')
):
    """
    Download a specific clip from a YouTube video

    - **url**: YouTube video URL
    - **start_time**: Clip start time in seconds
    - **end_time**: Clip end time in seconds
    - **padding**: Seconds to add before/after (default 5s)
    - **format**: Video quality (best, 1080p, 720p, etc.)

    The clip will be extracted with padding on both sides to ensure you don't miss context.
    Uses stream copy mode (no re-encoding) for fast, quality-preserving downloads.
    """
    try:
        logger.info(f"Clip download requested: {url} ({start_time}s → {end_time}s, padding: {padding}s)")

        filename, title, quality_metrics = youtube_service.download_clip(
            url=url,
            start_time=start_time,
            end_time=end_time,
            padding=padding,
            format=format
        )

        quality_list = [QualityMetrics(**quality_metrics)] if quality_metrics else None

        clip_duration = (end_time - start_time) + (padding * 2)

        return VideoResponse(
            message=f"Downloaded clip from: {title} ({clip_duration:.1f}s clip)",
            files=[filename],
            download_path=str(youtube_service.photos_dir),
            quality_metrics=quality_list
        )

    except Exception as e:
        logger.error(f"Error downloading clip: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
