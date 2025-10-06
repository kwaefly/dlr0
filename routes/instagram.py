from fastapi import APIRouter, HTTPException
from models.schemas import VideoRequest, VideoResponse, VideoInfo, FormatInfo
from services.instagram_service import InstagramService
from typing import List

router = APIRouter(prefix="/instagram", tags=["Instagram"])
instagram_service = InstagramService()

@router.post("/download", response_model=VideoResponse)
async def download_instagram_video(request: VideoRequest):
    """
    Download an Instagram video

    - **url**: Instagram video URL
    - **format_id**: Optional specific format ID
    """
    try:
        files, title = instagram_service.download_video(
            url=request.url,
            format_id=request.format_id
        )

        return VideoResponse(
            message=f"Downloaded: {title}",
            files=files,
            download_path=str(instagram_service.photos_dir)
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/info")
async def get_instagram_info(url: str) -> VideoInfo:
    """
    Get Instagram video metadata without downloading

    - **url**: Instagram video URL
    """
    try:
        info = instagram_service.get_video_info(url)
        return VideoInfo(**info)

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/formats")
async def get_instagram_formats(url: str) -> List[FormatInfo]:
    """
    Get available formats for an Instagram video

    - **url**: Instagram video URL
    """
    try:
        formats = instagram_service.get_video_formats(url)
        # Convert to FormatInfo models with filesize in MB
        return [
            FormatInfo(
                **{**fmt, 'filesize_mb': fmt['filesize'] / (1024 * 1024) if fmt['filesize'] else None}
            ) for fmt in formats
        ]

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
