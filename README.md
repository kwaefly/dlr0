# Video Downloader API

A modular FastAPI microservice for downloading videos to your Mac Photos folder, accessible from your phone via Tailscale.

## Features

- 🎥 **Multi-platform support**: YouTube, Twitter/X, and more
- 📱 **Mobile-friendly**: Clean web interface optimized for phones
- 🎯 **Platform-specific endpoints**: Dedicated endpoints for YouTube and Twitter
- 🏗️ **Modular architecture**: Easy to extend with new platforms
- 🔊 **Audio extraction**: Download YouTube audio as MP3
- 📋 **Playlist support**: Download entire YouTube playlists
- 📊 **Video info**: Get metadata without downloading

## Architecture

```
ffmpeg/
├── video_api.py           # Main FastAPI app
├── models/
│   └── schemas.py         # Pydantic models
├── services/
│   ├── video_downloader.py  # Base downloader service
│   ├── youtube_service.py   # YouTube-specific logic
│   └── twitter_service.py   # Twitter-specific logic
├── routes/
│   ├── general.py          # General endpoints + web UI
│   ├── youtube.py          # YouTube endpoints
│   └── twitter.py          # Twitter endpoints
├── templates/
│   └── index.html         # Web interface
└── static/
    ├── style.css          # Styles
    └── app.js             # Frontend JavaScript
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure ffmpeg is installed:
```bash
brew install ffmpeg
```

## Running the Service

Start the server:
```bash
cd /Users/repeat/repeatmediagroup/automations/dlr0
python video_api.py
```

The service will run on `http://0.0.0.0:8001`

Visit `http://localhost:8001/docs` for interactive API documentation.

## Access from Phone

1. Make sure Tailscale is running on your Mac Mini
2. Find your Mac Mini's Tailscale IP address:
   ```bash
   tailscale ip -4
   ```
3. On your phone (also connected to Tailscale), open:
   ```
   http://<mac-mini-tailscale-ip>:8001
   ```

## API Endpoints

### General Endpoints

- `GET /` - Mobile-friendly web interface
- `POST /download` - Smart download (auto-detects platform)
  ```json
  {"url": "https://..."}
  ```
- `GET /health` - Health check

### YouTube Endpoints

- `POST /youtube/download` - Download single YouTube video
  ```json
  {
    "url": "https://youtube.com/watch?v=...",
    "format": "1080p",  // optional: best, 2160p, 1440p, 1080p, 720p, 480p, 360p
    "audio_only": false  // optional: download as MP3
  }
  ```

- `POST /youtube/download-playlist` - Download YouTube playlist
  ```json
  {
    "url": "https://youtube.com/playlist?list=...",
    "max_videos": 10,  // optional: limit number of videos
    "format": "720p"   // optional: quality for all videos
  }
  ```

- `GET /youtube/info?url=<youtube_url>` - Get video metadata
- `GET /youtube/formats?url=<youtube_url>` - Get available formats/qualities

### Twitter/X Endpoints

- `POST /twitter/download` - Download video from Twitter/X post
  ```json
  {"url": "https://x.com/..."}
  ```

## Usage Examples

### Web Interface
1. Open the web interface in your browser
2. Paste a video URL
3. Click "Download"
4. Video saves to `~/Pictures/Downloaded Videos/`

### cURL Examples

**Smart download (any platform):**
```bash
curl -X POST http://localhost:8001/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=..."}'
```

**YouTube with specific quality:**
```bash
curl -X POST http://localhost:8001/youtube/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=...", "format": "1080p"}'
```

**YouTube audio only:**
```bash
curl -X POST http://localhost:8001/youtube/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=...", "audio_only": true}'
```

**Get video info:**
```bash
curl "http://localhost:8001/youtube/info?url=https://youtube.com/watch?v=..."
```

**Twitter download:**
```bash
curl -X POST http://localhost:8001/twitter/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://x.com/user/status/..."}'
```

## Running as a Background Service (Optional)

To keep the service running, you can use:

```bash
nohup python video_api.py > video_api.log 2>&1 &
```

Or create a LaunchAgent plist for automatic startup.

## Adding New Platforms

To add support for a new platform:

1. Create a service in `services/` (extend `VideoDownloader`)
2. Create routes in `routes/`
3. Add router to `video_api.py`
4. Update smart download logic in `routes/general.py` if needed
