# Video Downloader - Logging & Quality Tracking

The dlr0 video downloader now includes comprehensive logging and quality tracking to monitor file processing, output formats, file sizes, and detect quality degradation.

## Features

### 1. **Comprehensive Logging**
- All download operations are logged with timestamps
- Logs are written to both console and log files
- Daily log rotation with files saved to `~/Pictures/Downloaded Videos/logs/`

### 2. **Quality Metrics Tracking**
For each downloaded file, the system tracks:
- **File Information**: Name, size (MB and bytes), duration
- **Video Quality**: Resolution, FPS, codec, pixel format, bitrate
- **Audio Quality**: Codec, bitrate, sample rate
- **Container Format**: MP4, WebM, etc.

### 3. **Quality Degradation Detection**
The system can compare source and output quality to detect:
- Resolution downscaling
- Bitrate reduction (>20% triggers warning)
- Codec changes
- Frame rate reduction

## Log File Location

All logs are stored in a single file:
```
/Users/repeat/repeatmediagroup/automations/dlr0/logs/video_downloader.log
```

This single log file captures all downloads across all platforms (YouTube, Twitter, TikTok, Instagram, etc.).

## Log Levels

- **DEBUG**: Detailed technical information (file only)
- **INFO**: General progress updates (console + file)
- **WARNING**: Quality degradation warnings (console + file)
- **ERROR**: Download failures and errors (console + file)

## Example Log Output

### Single Video Download
```
[2025-10-07 18:30:45] INFO     - ================================================================================
[2025-10-07 18:30:45] INFO     - Starting YouTube download: https://youtube.com/watch?v=example
[2025-10-07 18:30:45] INFO     - Requested format: 1080p, Audio only: False
[2025-10-07 18:30:45] INFO     - Video title: Example Video Title
[2025-10-07 18:30:45] INFO     - Duration: 180s, Uploader: Example Channel
[2025-10-07 18:30:46] INFO     - Found 25 video formats. Best: 1920x1080
[2025-10-07 18:30:46] INFO     - Best available quality: 1920x1080 @ 30.0fps, vp9
[2025-10-07 18:30:46] INFO     - Estimated source size: 45.23 MB
[2025-10-07 18:30:46] INFO     - Downloading video with format selector: bestvideo[height<=1080][ext=mp4]+bestaudio[ext=m4a]/best[height<=1080]
[2025-10-07 18:30:46] INFO     - Output path: /Users/you/Pictures/Downloaded Videos/Example_Video_Title_20251007_183046.mp4
[2025-10-07 18:30:46] INFO     - Starting download...
[2025-10-07 18:31:15] INFO     - Download completed!
[2025-10-07 18:31:15] INFO     - Analyzing downloaded file: Example_Video_Title_20251007_183046.mp4
[2025-10-07 18:31:15] INFO     - ============================================================
[2025-10-07 18:31:15] INFO     - Downloaded File Quality Metrics:
[2025-10-07 18:31:15] INFO     -   File: Example_Video_Title_20251007_183046.mp4
[2025-10-07 18:31:15] INFO     -   Size: 43.87 MB (45,998,234 bytes)
[2025-10-07 18:31:15] INFO     -   Duration: 180.0s
[2025-10-07 18:31:15] INFO     -   Resolution: 1920x1080 @ 30.0 fps
[2025-10-07 18:31:15] INFO     -   Video Codec: h264 (H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10)
[2025-10-07 18:31:15] INFO     -   Pixel Format: yuv420p
[2025-10-07 18:31:15] INFO     -   Bitrate: 1.95 Mbps (1950.5 kbps)
[2025-10-07 18:31:15] INFO     -   Audio: aac @ 128.0 kbps
[2025-10-07 18:31:15] INFO     -   Container: mov,mp4,m4a,3gp,3g2,mj2
[2025-10-07 18:31:15] INFO     - ============================================================
[2025-10-07 18:31:15] INFO     - ================================================================================
```

### Quality Degradation Warning Example
```
[2025-10-07 18:32:10] WARNING  -   ⚠️  Resolution downscaled: 1920x1080 → 1280x720
[2025-10-07 18:32:10] WARNING  -   ⚠️  Bitrate reduced significantly: 4.5 Mbps → 2.1 Mbps (46.7%)
```

## API Response Format

The VideoResponse now includes quality metrics:

```json
{
  "message": "Downloaded: Example Video Title",
  "files": ["Example_Video_Title_20251007_183046.mp4"],
  "download_path": "/Users/you/Pictures/Downloaded Videos",
  "quality_metrics": [
    {
      "file_name": "Example_Video_Title_20251007_183046.mp4",
      "file_size_mb": 43.87,
      "file_size_bytes": 45998234,
      "duration_seconds": 180.0,
      "resolution": "1920x1080",
      "width": 1920,
      "height": 1080,
      "video_codec": "h264",
      "video_codec_long": "H.264 / AVC / MPEG-4 AVC / MPEG-4 part 10",
      "pixel_format": "yuv420p",
      "fps": 30.0,
      "bitrate_mbps": 1.95,
      "bitrate_kbps": 1950.5,
      "audio_codec": "aac",
      "audio_bitrate_kbps": 128.0,
      "container_format": "mov,mp4,m4a,3gp,3g2,mj2"
    }
  ]
}
```

## Quality Comparison

The system can compare source and output quality:

```json
{
  "quality_comparison": {
    "has_degradation": true,
    "warnings": [
      "Resolution downscaled: 1920x1080 → 1280x720",
      "Bitrate reduced significantly: 4.5 Mbps → 2.1 Mbps (46.7%)"
    ],
    "changes": {
      "resolution": {
        "source": "1920x1080",
        "output": "1280x720"
      },
      "bitrate_mbps": {
        "source": 4.5,
        "output": 2.1,
        "ratio": 0.467
      }
    }
  }
}
```

## Dependencies

The quality detection system requires `ffprobe` (part of FFmpeg):

```bash
# macOS
brew install ffmpeg

# Ubuntu/Debian
sudo apt-get install ffmpeg

# Verify installation
ffprobe -version
```

## Using the Quality Metrics

### In Python Scripts
```python
from services.youtube_service import YouTubeService

youtube = YouTubeService()
files, title, quality_metrics, source_info = youtube.download_video(
    url="https://youtube.com/watch?v=example",
    format="1080p"
)

if quality_metrics:
    print(f"Downloaded: {quality_metrics['file_name']}")
    print(f"Size: {quality_metrics['file_size_mb']} MB")
    print(f"Resolution: {quality_metrics['resolution']}")
    print(f"Bitrate: {quality_metrics['bitrate_mbps']} Mbps")
```

### Via API
```bash
# Download and get quality metrics
curl -X POST "http://localhost:8001/youtube/download" \
  -H "Content-Type: application/json" \
  -d '{"url": "https://youtube.com/watch?v=example", "format": "1080p"}'
```

## Quality Detection Technical Details

### Metrics Extraction
- Uses `ffprobe` to analyze video files
- Extracts data from video and audio streams
- Calculates bitrates from stream metadata
- Estimates file quality based on codec and compression

### Degradation Detection Thresholds
- **Resolution**: Any downscaling is flagged
- **Bitrate**: >20% reduction triggers warning
- **FPS**: Any frame rate reduction is flagged
- **Codec**: Changes are logged but not flagged as degradation

## Troubleshooting

### No Quality Metrics Shown
- Ensure `ffprobe` is installed and in PATH
- Check log file for detailed error messages
- Verify downloaded file exists and is valid

### Logs Not Appearing
- Check log directory: `~/Pictures/Downloaded Videos/logs/`
- Verify write permissions on the directory
- Check console output for initialization messages

### Quality Comparison Not Working
- Source quality detection requires yt-dlp metadata
- Some platforms may not provide complete format information
- Check logs for "Unable to compare" messages
