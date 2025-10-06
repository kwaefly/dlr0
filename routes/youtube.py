from fastapi import APIRouter, HTTPException
from models.schemas import YouTubeRequest, YouTubePlaylistRequest, VideoResponse, VideoInfo
from services.youtube_service import YouTubeService
from typing import List, Dict

router = APIRouter(prefix="/youtube", tags=["YouTube"])
youtube_service = YouTubeService()

@router.post("/download", response_model=VideoResponse)
async def download_youtube_video(request: YouTubeRequest):
    """
    Download a single YouTube video

    - **url**: YouTube video URL
    - **format**: Video quality (best, 1080p, 720p, 480p, 360p)
    - **audio_only**: Download audio only as MP3
    """
    try:
        files, title = youtube_service.download_video(
            url=request.url,
            format=request.format,
            audio_only=request.audio_only
        )

        return VideoResponse(
            message=f"Downloaded: {title}",
            files=files,
            download_path=str(youtube_service.photos_dir)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/download-playlist", response_model=VideoResponse)
async def download_youtube_playlist(request: YouTubePlaylistRequest):
    """
    Download YouTube playlist

    - **url**: YouTube playlist URL
    - **max_videos**: Maximum number of videos to download (optional)
    - **format**: Video quality for all videos
    """
    try:
        files, playlist_title = youtube_service.download_playlist(
            url=request.url,
            max_videos=request.max_videos,
            format=request.format
        )

        return VideoResponse(
            message=f"Downloaded {len(files)} videos from: {playlist_title}",
            files=files,
            download_path=str(youtube_service.photos_dir)
        )

    except Exception as e:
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
