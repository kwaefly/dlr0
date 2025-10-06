from fastapi import APIRouter, HTTPException
from models.schemas import VideoRequest, VideoResponse, VideoInfo, FormatInfo
from services.tiktok_service import TikTokService
from typing import List

router = APIRouter(prefix="/tiktok", tags=["TikTok"])
tiktok_service = TikTokService()

@router.post("/download", response_model=VideoResponse)
async def download_tiktok_video(request: VideoRequest):
    """
    Download a TikTok video

    - **url**: TikTok video URL
    - **format_id**: Optional specific format ID
    """
    try:
        files, title = tiktok_service.download_video(
            url=request.url,
            format_id=request.format_id
        )

        return VideoResponse(
            message=f"Downloaded: {title}",
            files=files,
            download_path=str(tiktok_service.photos_dir)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/info")
async def get_tiktok_info(url: str) -> VideoInfo:
    """
    Get TikTok video metadata without downloading

    - **url**: TikTok video URL
    """
    try:
        info = tiktok_service.get_video_info(url)
        return VideoInfo(**info)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/formats")
async def get_tiktok_formats(url: str) -> List[FormatInfo]:
    """
    Get available formats for a TikTok video

    - **url**: TikTok video URL
    """
    try:
        formats = tiktok_service.get_video_formats(url)
        # Convert to FormatInfo models with filesize in MB
        return [
            FormatInfo(
                **{**fmt, 'filesize_mb': fmt['filesize'] / (1024 * 1024) if fmt['filesize'] else None}
            ) for fmt in formats
        ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
