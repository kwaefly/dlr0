from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from starlette.requests import Request
from models.schemas import VideoRequest, VideoResponse, HealthResponse, VideoInfoWithFormats, FormatInfo
from services.youtube_service import YouTubeService
from services.twitter_service import TwitterService
from services.tiktok_service import TikTokService
from services.instagram_service import InstagramService

router = APIRouter(tags=["General"])
templates = Jinja2Templates(directory="templates")

youtube_service = YouTubeService()
twitter_service = TwitterService()
tiktok_service = TikTokService()
instagram_service = InstagramService()

@router.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Serve the main web interface"""
    return templates.TemplateResponse("index.html", {"request": request})

@router.get("/video-info")
async def get_video_info(url: str) -> VideoInfoWithFormats:
    """
    Get video information and available formats without downloading

    - **url**: Video URL (YouTube, Twitter/X, TikTok, Instagram, etc.)
    """
    try:
        url_lower = url.lower()

        # Detect platform and use appropriate service
        if 'youtube.com' in url_lower or 'youtu.be' in url_lower:
            info = youtube_service.get_video_info(url)
            formats = youtube_service.get_video_formats(url)
            platform = "YouTube"
        elif 'twitter.com' in url_lower or 'x.com' in url_lower:
            info = twitter_service.get_video_info(url)
            video_urls, _ = twitter_service.get_video_urls(url)
            # Twitter doesn't have multiple formats via yt-dlp, create a single format entry
            formats = [{
                'format_id': 'best',
                'resolution': 'best',
                'height': 0,
                'ext': 'mp4',
                'filesize': None
            }]
            platform = "Twitter/X"
        elif 'tiktok.com' in url_lower:
            info = tiktok_service.get_video_info(url)
            formats = tiktok_service.get_video_formats(url)
            platform = "TikTok"
        elif 'instagram.com' in url_lower:
            info = instagram_service.get_video_info(url)
            formats = instagram_service.get_video_formats(url)
            platform = "Instagram"
        else:
            # Try generic yt-dlp for other platforms
            info = youtube_service.get_video_info(url)
            formats = youtube_service.get_video_formats(url)
            platform = "Video"

        # Convert formats to FormatInfo models with filesize in MB
        format_infos = [
            FormatInfo(
                **{**fmt, 'filesize_mb': fmt['filesize'] / (1024 * 1024) if fmt.get('filesize') else None}
            ) for fmt in formats
        ]

        return VideoInfoWithFormats(
            title=info['title'],
            duration=info.get('duration'),
            thumbnail=info.get('thumbnail'),
            uploader=info.get('uploader'),
            platform=platform,
            formats=format_infos
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/download", response_model=VideoResponse)
async def download_video(request: VideoRequest):
    """
    Smart download endpoint that detects platform and downloads accordingly

    - **url**: Video URL (YouTube, Twitter/X, TikTok, Instagram, etc.)
    - **format_id**: Optional format ID to download specific quality
    """
    try:
        url = request.url.lower()

        # Detect platform and use appropriate service
        if 'youtube.com' in url or 'youtu.be' in url:
            if request.format_id:
                files, title = youtube_service.download_video(request.url, format=request.format_id)
            else:
                files, title = youtube_service.download_video(request.url)
            platform = "YouTube"
        elif 'twitter.com' in url or 'x.com' in url:
            files, title = twitter_service.download_video(request.url)
            platform = "Twitter/X"
        elif 'tiktok.com' in url:
            files, title = tiktok_service.download_video(request.url, format_id=request.format_id)
            platform = "TikTok"
        elif 'instagram.com' in url:
            files, title = instagram_service.download_video(request.url, format_id=request.format_id)
            platform = "Instagram"
        else:
            # Try generic yt-dlp download for other platforms
            files, title = youtube_service.download_video(request.url)
            platform = "Video"

        return VideoResponse(
            message=f"Downloaded from {platform}: {title}",
            files=files,
            download_path=str(youtube_service.photos_dir)
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health", response_model=HealthResponse)
async def health():
    """Health check endpoint"""
    return HealthResponse(
        status="ok",
        photos_dir=str(youtube_service.photos_dir)
    )
