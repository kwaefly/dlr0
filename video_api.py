from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
import logging

from routes import general, youtube, twitter, tiktok, instagram
from config.logging_config import setup_logging

# Initialize logging system
setup_logging()
logger = logging.getLogger('dlr0')

app = FastAPI(
    title="Video Downloader API",
    description="Modular video downloader supporting YouTube, Twitter/X, TikTok, Instagram, and more with quality tracking",
    version="2.2.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(general.router)
app.include_router(youtube.router)
app.include_router(twitter.router)
app.include_router(tiktok.router)
app.include_router(instagram.router)

logger.info("Video Downloader API initialized")

if __name__ == "__main__":
    import uvicorn
    logger.info("Starting Video Downloader API server on port 8002...")
    uvicorn.run(app, host="0.0.0.0", port=8002)
