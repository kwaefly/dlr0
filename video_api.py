from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from routes import general, youtube, twitter, tiktok, instagram

app = FastAPI(
    title="Video Downloader API",
    description="Modular video downloader supporting YouTube, Twitter/X, TikTok, Instagram, and more",
    version="2.1.0"
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Include routers
app.include_router(general.router)
app.include_router(youtube.router)
app.include_router(twitter.router)
app.include_router(tiktok.router)
app.include_router(instagram.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
