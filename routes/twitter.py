from fastapi import APIRouter, HTTPException
from models.schemas import VideoRequest, VideoResponse, QualityMetrics
from services.twitter_service import TwitterService
import logging

logger = logging.getLogger('dlr0.routes.twitter')
router = APIRouter(prefix="/twitter", tags=["Twitter/X"])
twitter_service = TwitterService()

@router.post("/download", response_model=VideoResponse)
async def download_twitter_video(request: VideoRequest):
    """
    Download video(s) from Twitter/X post with quality tracking

    - **url**: Twitter/X post URL containing video

    Returns quality metrics showing source and output video properties.
    """
    try:
        files, title, quality_metrics_list = twitter_service.download_video(request.url)

        # Convert quality metrics to schema format
        quality_list = [QualityMetrics(**metrics) for metrics in quality_metrics_list] if quality_metrics_list else None

        return VideoResponse(
            message=f"Downloaded {len(files)} video(s) from Twitter/X",
            files=files,
            download_path=str(twitter_service.photos_dir),
            quality_metrics=quality_list
        )

    except ValueError as e:
        logger.error(f"Error downloading Twitter video: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error downloading Twitter video: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))
