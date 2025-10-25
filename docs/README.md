# Video Downloader API

A modular FastAPI microservice for downloading videos to your Mac Photos folder, accessible from your phone via Tailscale.

## Features

- 🎥 **Multi-platform support**: YouTube, Twitter/X, TikTok, Instagram, and more
- 📱 **Mobile-friendly**: Clean web interface optimized for phones
- 🎯 **Platform-specific endpoints**: Dedicated endpoints for YouTube and Twitter
- 🏗️ **Modular architecture**: Easy to extend with new platforms
- 🔊 **Audio extraction**: Download YouTube audio as MP3
- 📋 **Playlist support**: Download entire YouTube playlists
- 📊 **Video info**: Get metadata without downloading
- 📈 **Quality tracking**: Comprehensive logging of video quality metrics
- ⚠️ **Degradation detection**: Automatic detection of quality loss during processing
- 📝 **Detailed logging**: File sizes, codecs, bitrates, resolutions tracked and logged
- 🔥 **YouTube Heatmap Analysis**: Identify most-replayed moments with clip timecodes and captions

## Architecture

```
dlr0/
├── video_api.py                    # Main FastAPI app
├── models/
│   └── schemas.py                  # Pydantic models (includes quality metrics)
├── services/
│   ├── video_downloader.py         # Base downloader service with logging
│   ├── youtube_service.py          # YouTube-specific logic
│   ├── youtube_heatmap_service.py  # YouTube heatmap analysis
│   ├── twitter_service.py          # Twitter-specific logic
│   ├── tiktok_service.py           # TikTok-specific logic
│   └── instagram_service.py        # Instagram-specific logic
├── routes/
│   ├── general.py                  # General endpoints + web UI
│   ├── youtube.py                  # YouTube endpoints (includes heatmap)
│   ├── twitter.py                  # Twitter endpoints
│   ├── tiktok.py                   # TikTok endpoints
│   └── instagram.py                # Instagram endpoints
├── config/
│   └── logging_config.py           # Logging configuration
├── utils/
│   └── quality_detector.py         # Video quality analysis using ffprobe
├── templates/
│   └── index.html                  # Web interface (with tabs)
└── static/
    ├── style.css                   # Styles
    └── app.js                      # Frontend JavaScript
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure ffmpeg is installed (required for downloads and quality detection):
```bash
brew install ffmpeg
```

> **Note**: ffmpeg includes `ffprobe` which is used for quality metrics detection.

## Running the Service

Start the server:
```bash
cd /Users/repeat/repeatmediagroup/automations/dlr0
python video_api.py
```

The service will run on `http://0.0.0.0:8002`

Visit `http://localhost:8002/docs` for interactive API documentation.

## Access from Phone

1. Make sure Tailscale is running on your Mac Mini
2. Find your Mac Mini's Tailscale IP address:
   ```bash
   tailscale ip -4
   ```
3. On your phone (also connected to Tailscale), open:
   ```
   http://<mac-mini-tailscale-ip>:8002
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
- `GET /youtube/heatmap?url=<youtube_url>` - Analyze YouTube heatmap for peak moments
  - Returns baseline statistics, all markers, and detected peaks with timecodes & captions
  - Perfect for identifying clip-worthy moments

### Twitter/X Endpoints

- `POST /twitter/download` - Download video from Twitter/X post
  ```json
  {"url": "https://x.com/..."}
  ```

## Usage Examples

### Web Interface

**Download Tab:**
1. Open the web interface in your browser
2. Paste a video URL
3. Click "Get Info" to preview quality options
4. Select your desired quality
5. Click "Download Selected Format"
6. Video saves to `~/Pictures/Downloaded Videos/`

**Heatmap Analysis Tab:**
1. Switch to the "Heatmap Analysis" tab
2. Paste a YouTube URL
3. Click "Analyze Heatmap"
4. View the interactive chart showing replay intensity over time
5. See detected peak moments with:
   - IN/OUT timecodes (HH:MM:SS format)
   - Duration and intensity metrics
   - Associated captions
6. Click "Copy Timecodes" to copy clip markers for editing

For detailed heatmap documentation, see [HEATMAP.md](HEATMAP.md).

### cURL Examples

**Smart download (any platform):**
```bash
curl -X POST http://localhost:8002/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=..."}'
```

**YouTube with specific quality:**
```bash
curl -X POST http://localhost:8002/youtube/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=...", "format": "1080p"}'
```

**YouTube audio only:**
```bash
curl -X POST http://localhost:8002/youtube/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=...", "audio_only": true}'
```

**Get video info:**
```bash
curl "http://localhost:8002/youtube/info?url=https://youtube.com/watch?v=..."
```

**Twitter download:**
```bash
curl -X POST http://localhost:8002/twitter/download \
  -H "Content-Type: application/json" \
  -d '{"url": "https://x.com/user/status/..."}'
```

**Analyze YouTube heatmap:**
```bash
curl "http://localhost:8002/youtube/heatmap?url=https://youtube.com/watch?v=..."
```

## Quality Tracking & Logging

The app now includes comprehensive logging and quality metrics tracking! 📊

### Features
- **Stream copy mode**: Downloads use `-c copy` to avoid re-encoding (preserves quality!)
- **Automatic quality detection** using ffprobe
- **Source vs output comparison**: See exactly what you requested vs what you got
- **File size tracking** (MB and bytes)
- **Video metrics**: resolution, codec, bitrate, FPS, pixel format
- **Audio metrics**: codec, bitrate, sample rate
- **Degradation warnings** when quality is reduced

### Log Files
Logs are automatically saved to:
```
/Users/repeat/repeatmediagroup/automations/dlr0/logs/video_downloader.log
```

One continuous log file for all downloads across all platforms.

### Example Response with Quality Metrics
```json
{
  "message": "Downloaded: Example Video",
  "files": ["Example_Video_20251007_183046.mp4"],
  "download_path": "/Users/you/Pictures/Downloaded Videos",
  "quality_metrics": [
    {
      "file_name": "Example_Video_20251007_183046.mp4",
      "file_size_mb": 43.87,
      "resolution": "1920x1080",
      "fps": 30.0,
      "video_codec": "h264",
      "bitrate_mbps": 1.95,
      "audio_codec": "aac"
    }
  ]
}
```

### Viewing Logs
```bash
# View log in real-time
tail -f /Users/repeat/repeatmediagroup/automations/dlr0/logs/video_downloader.log

# View recent entries
tail -100 /Users/repeat/repeatmediagroup/automations/dlr0/logs/video_downloader.log
```

For detailed logging documentation, see [LOGGING.md](LOGGING.md).

**Important**: The app uses stream copy mode (`-c copy`) to prevent re-encoding and preserve quality. See [QUALITY_EXPLAINED.md](QUALITY_EXPLAINED.md) for details on how quality is preserved.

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
