from pydantic import BaseModel, Field
from typing import List, Optional

class VideoRequest(BaseModel):
    """Generic video download request"""
    url: str = Field(..., description="URL of the video to download")
    format_id: Optional[str] = Field(None, description="Specific format ID to download")

class YouTubeRequest(BaseModel):
    """YouTube-specific download request"""
    url: str = Field(..., description="YouTube video URL")
    format: Optional[str] = Field("best", description="Video format/quality (best, 1080p, 720p, etc.)")
    audio_only: Optional[bool] = Field(False, description="Download audio only")

class YouTubePlaylistRequest(BaseModel):
    """YouTube playlist download request"""
    url: str = Field(..., description="YouTube playlist URL")
    max_videos: Optional[int] = Field(None, description="Maximum number of videos to download")
    format: Optional[str] = Field("best", description="Video format/quality")

class VideoResponse(BaseModel):
    """Response after successful download"""
    message: str
    files: List[str]
    download_path: str

class VideoInfo(BaseModel):
    """Video metadata"""
    title: str
    duration: Optional[float] = None
    thumbnail: Optional[str] = None
    uploader: Optional[str] = None
    upload_date: Optional[str] = None

class FormatInfo(BaseModel):
    """Video format information"""
    format_id: str
    resolution: str
    height: int
    width: Optional[int] = None
    ext: str
    filesize: Optional[int] = None
    filesize_mb: Optional[float] = None
    fps: Optional[int] = None
    vcodec: Optional[str] = None
    tbr: Optional[float] = None  # Total bitrate in kbps

class VideoInfoWithFormats(BaseModel):
    """Video metadata with available formats"""
    title: str
    duration: Optional[float] = None
    thumbnail: Optional[str] = None
    uploader: Optional[str] = None
    platform: str
    formats: List[FormatInfo]

class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    photos_dir: str
