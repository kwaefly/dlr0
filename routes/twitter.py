from fastapi import APIRouter, HTTPException
from models.schemas import VideoRequest, VideoResponse
from services.twitter_service import TwitterService

router = APIRouter(prefix="/twitter", tags=["Twitter/X"])
twitter_service = TwitterService()

@router.post("/download", response_model=VideoResponse)
async def download_twitter_video(request: VideoRequest):
    """
    Download video(s) from Twitter/X post

    - **url**: Twitter/X post URL containing video
    """
    try:
        files, title = twitter_service.download_video(request.url)

        return VideoResponse(
            message=f"Downloaded {len(files)} video(s) from Twitter/X",
            files=files,
            download_path=str(twitter_service.photos_dir)
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
