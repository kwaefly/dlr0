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

# Service instances
youtube_service = YouTubeService()
twitter_service = TwitterService()
tiktok_service = TikTokService()
instagram_service = InstagramService()

# Platform detection configuration
PLATFORM_CONFIG = {
    'youtube': {
        'patterns': ['youtube.com', 'youtu.be'],
        'service': youtube_service,
        'name': 'YouTube',
        'has_formats': True,
    },
    'twitter': {
        'patterns': ['twitter.com', 'x.com'],
        'service': twitter_service,
        'name': 'Twitter/X',
        'has_formats': False,
    },
    'tiktok': {
        'patterns': ['tiktok.com'],
        'service': tiktok_service,
        'name': 'TikTok',
        'has_formats': True,
    },
    'instagram': {
        'patterns': ['instagram.com'],
        'service': instagram_service,
        'name': 'Instagram',
        'has_formats': True,
    },
}

def detect_platform(url: str):
    """Detect platform from URL and return config"""
    url_lower = url.lower()
    for platform_key, config in PLATFORM_CONFIG.items():
        if any(pattern in url_lower for pattern in config['patterns']):
            return config
    # Default to YouTube service for unknown platforms
    return {
        'service': youtube_service,
        'name': 'Video',
        'has_formats': True,
    }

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
        platform_config = detect_platform(url)
        service = platform_config['service']

        # Get video info
        info = service.get_video_info(url)

        # Get formats (Twitter gets a default format)
        if platform_config.get('has_formats', True):
            formats = service.get_video_formats(url)
        else:
            formats = [{
                'format_id': 'best',
                'resolution': 'best',
                'height': 0,
                'ext': 'mp4',
                'filesize': None
            }]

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
            platform=platform_config['name'],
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
        platform_config = detect_platform(request.url)
        service = platform_config['service']

        # Download video - handle different service signatures
        if service == youtube_service:
            # YouTube has different parameter name and returns 4 values
            if request.format_id:
                result = service.download_video(request.url, format=request.format_id)
            else:
                result = service.download_video(request.url)
            files, title = result[0], result[1]
        else:
            # Other services return 3 values (files, title, quality_metrics)
            result = service.download_video(request.url, format_id=request.format_id)
            files, title = result[0], result[1]

        return VideoResponse(
            message=f"Downloaded from {platform_config['name']}: {title}",
            files=files,
            download_path=str(service.photos_dir)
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
