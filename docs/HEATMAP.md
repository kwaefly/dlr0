# YouTube Heatmap Analysis 🔥

The YouTube Heatmap Analysis feature identifies the most-replayed moments in YouTube videos to help you find clip-worthy content quickly.

## Overview

YouTube's "most replayed" heatmap shows where viewers rewatch content. This feature:
- Extracts and analyzes this heatmap data
- Calculates statistical baselines to identify true peaks
- Provides precise IN/OUT timecodes for clipping
- Matches captions to peak moments
- Visualizes data in an interactive chart

## How It Works

### 1. Data Extraction
The service uses `yt-dlp` to extract YouTube's internal heatmap data, which contains:
- Time segments (usually ~27 second chunks)
- Intensity scores (normalized 0-1) showing replay frequency
- Video metadata

### 2. Baseline Calculation
To distinguish genuine peaks from normal engagement, we calculate:
- **Mean**: Average intensity across all segments
- **Median**: Middle value of intensity distribution
- **Standard Deviation**: Measure of intensity variance

### 3. Peak Detection
Peaks are detected using a **2x baseline threshold**:
- Any segment with intensity ≥ 2× the mean is considered a peak
- IN/OUT points extend from the **first second above baseline** to capture context
- This prevents clipping content too short and missing buildup/payoff

### 4. Caption Matching
The service:
- Extracts available captions (manual or auto-generated)
- Matches captions to peak timecodes by timestamp overlap
- Provides context for what's happening in each peak moment

## Web Interface Usage

### Accessing Heatmap Analysis
1. Open the dlr0 web interface
2. Click the **"Heatmap Analysis"** tab
3. Paste a YouTube URL
4. Click **"Analyze Heatmap"**

### Understanding the Results

#### Baseline Statistics Panel
Shows the statistical foundation for peak detection:
- **Mean**: Average replay intensity
- **Median**: Middle value (less affected by outliers)
- **Std Dev**: How much variance exists
- **Peak Threshold**: The 2x mean cutoff for peak detection

#### Interactive Chart
- **X-axis**: Video timeline in HH:MM:SS format
- **Y-axis**: Replay intensity (0-1 scale)
- **Blue line**: Actual replay intensity (with gradient fill)
- **Gray dashed line**: Baseline (mean)
- **Red dashed line**: Peak threshold (2x baseline)
- **Hover**: See exact values at any point

#### Peak Cards
Each detected peak shows:
- **#N**: Peak rank by intensity
- **Timecode**: IN → OUT in HH:MM:SS format
- **Duration**: Length of the peak segment
- **Intensity**: Maximum intensity score
- **vs Baseline**: How many times above baseline (e.g., 3.2x)
- **Captions**: What's being said during this moment
- **Copy Timecodes Button**: One-click copy of IN/OUT timecodes for manual editing
- **Download Clip Button**: Automatically download just that clip with 5s padding

### Example Workflows

#### Workflow 1: Automatic Clip Download
```
1. User finds a podcast episode on YouTube
2. Pastes URL into Heatmap Analysis tab
3. Reviews the chart to see engagement spikes
4. Finds #1 peak: "15:33 → 16:00" (27.4s) - 14.2x baseline
5. Reads caption: "And then Kobe said..."
6. Clicks "Download Clip"
7. Gets ready-to-use clip with 5s padding on each side
8. Uploads directly to social media
```

#### Workflow 2: Manual Editing with Timecodes
```
1. Analyze video heatmap
2. Find multiple interesting peaks
3. Click "Copy Timecodes" for each peak
4. Paste all timecodes into editing software
5. Manually trim and adjust as needed
6. Export final clips
```

## API Usage

### Heatmap Analysis Endpoint
```
GET /youtube/heatmap?url=<youtube_url>
```

#### Example Request
```bash
curl "http://localhost:8002/youtube/heatmap?url=https://www.youtube.com/watch?v=EGI1DraQQzc"
```

### Clip Download Endpoint
```
POST /youtube/download-clip
```

#### Parameters
- `url` (required): YouTube video URL
- `start_time` (required): Clip start time in seconds
- `end_time` (required): Clip end time in seconds
- `padding` (optional): Seconds to add before/after, default 5.0
- `format` (optional): Video quality (best, 1080p, 720p, etc.), default 'best'

#### Example Request
```bash
curl -X POST "http://localhost:8002/youtube/download-clip" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "url=https://www.youtube.com/watch?v=EGI1DraQQzc" \
  -d "start_time=933" \
  -d "end_time=960" \
  -d "padding=5.0" \
  -d "format=best"
```

#### Response
```json
{
  "message": "Downloaded clip from: Video Title (37.0s clip)",
  "files": ["Video_Title_clip_00-15-28_00-16-05.mp4"],
  "download_path": "/Users/you/Pictures/Downloaded Videos",
  "quality_metrics": [...]
}
```

### Response Structure
```json
{
  "video_info": {
    "title": "Video Title",
    "url": "https://youtube.com/watch?v=...",
    "duration": 2743,
    "duration_hhmmss": "00:45:43"
  },
  "baseline": {
    "mean": 0.0523,
    "median": 0.0412,
    "std_dev": 0.0891,
    "min": 0.0,
    "max": 1.0
  },
  "markers": [
    {
      "start_seconds": 0.0,
      "end_seconds": 27.43,
      "start_hhmmss": "00:00:00",
      "end_hhmmss": "00:00:27",
      "intensity": 0.1412
    },
    // ... more markers
  ],
  "peaks": [
    {
      "in_timecode": "00:15:33",
      "out_timecode": "00:16:00",
      "in_seconds": 933.0,
      "out_seconds": 960.0,
      "duration": 27.0,
      "max_intensity": 1.0,
      "intensity_vs_baseline": 19.12,
      "captions": [
        {
          "timecode": "00:15:35",
          "text": "And then Kobe said..."
        }
      ]
    }
  ],
  "captions_available": true,
  "total_captions": 342
}
```

### Error Responses
If no heatmap data is available:
```json
{
  "error": "No heatmap data available for this video",
  "video_info": {
    "title": "Video Title",
    "url": "...",
    "duration": 0
  }
}
```

## Technical Details

### Peak Detection Algorithm
```python
threshold = baseline_mean * 2.0

# Start of peak: when intensity crosses 2x threshold
# IN point: backtrack to first moment above baseline
# OUT point: extend forward to last moment above baseline
```

This approach ensures:
- Only significant peaks are detected (2x threshold)
- Context is preserved (extends to baseline)
- No premature clipping

### Clip Download Process
When you click "Download Clip":

1. **Padding Applied**: Adds 5 seconds before and after the detected peak
   - IN: `start_time - 5s`
   - OUT: `end_time + 5s`
   - Ensures you capture buildup and payoff

2. **Fast Download**: Uses yt-dlp with ffmpeg external downloader
   - Downloads only the requested time range
   - No need to download full video first

3. **Stream Copy Mode**: Uses `-c copy` flag
   - No re-encoding = no quality loss
   - Much faster than re-encoding
   - Preserves original codecs and bitrates

4. **Smart Filename**: Automatically generates descriptive names
   - Format: `VideoTitle_clip_HH-MM-SS_HH-MM-SS.mp4`
   - Example: `Podcast_Episode_clip_00-15-28_00-16-05.mp4`

### Caption Extraction
Captions are extracted with preference order:
1. Manual/uploaded captions (higher quality)
2. Auto-generated captions (fallback)

Supports:
- Multiple languages (defaults to English)
- Timestamp-accurate matching
- JSON3 format for best quality

### Performance
- **Heatmap analysis**: 5-15 seconds
  - Depends on video length and caption availability
  - No caching (always fresh data)
- **Clip download**: 10-60 seconds
  - Depends on clip length and internet speed
  - Stream copy mode is much faster than re-encoding
  - Downloads only the specific time range

## Use Cases

### Content Creators
- Find your best moments for YouTube Shorts
- Identify engagement peaks for promotion
- Create highlight reels from long content

### Editors
- Quickly locate clip-worthy segments
- Get precise timecodes with context
- See what's being said at peak moments

### Researchers
- Analyze viewer behavior patterns
- Study engagement across videos
- Identify viral moments

### Podcasters
- Extract best clips for social media
- Find quotable moments with transcripts
- Optimize episode highlights

## Limitations

### Video Requirements
- Must be a YouTube video
- Must have heatmap data (public videos with sufficient views)
- New videos may not have heatmap data yet

### Heatmap Availability
Not all videos have heatmap data. YouTube generates heatmaps for:
- Videos with sufficient engagement
- Public videos (not private/unlisted)
- Videos that have been live for some time

### Caption Accuracy
- Auto-generated captions may have errors
- Timing may be slightly off
- Not all videos have captions

## Tips & Best Practices

### Finding Good Clips
1. **Sort by intensity**: Top peaks are usually best
2. **Check duration**: 15-60s clips work best for most platforms
3. **Read captions**: Ensure the moment makes sense standalone
4. **Add context**: Use the IN point extension for setup

### Adjusting Clips

**Automatic Downloads:**
Downloaded clips include 5s padding by default:
- Review the full clip before publishing
- Trim padding if not needed
- Extend if more context is required

**Manual Timecode Editing:**
The provided timecodes are starting points:
- **IN point**: May need to trim forward if there's silence
- **OUT point**: Extend if the payoff comes right after
- **Context**: Review 5-10s before/after for better clips

**Timecode Accuracy Note:**
Current timecodes are accurate to ±15 seconds due to YouTube heatmap granularity. We will improve this precision in future updates. For now:
- Use downloaded clips as rough cuts
- Fine-tune in your editor
- Padding helps ensure you don't miss key moments

### Batch Processing
For multiple videos:
1. Analyze each video
2. Copy all peak timecodes
3. Create a spreadsheet with video IDs and timecodes
4. Batch process in your editor

## Troubleshooting

### "No heatmap data available"
- Video is too new (wait a few days)
- Video is private/unlisted
- Video hasn't received enough engagement
- Try a different video

### Missing Captions
- Enable auto-generated captions on YouTube
- Wait for YouTube to process captions
- Consider manual transcription

### Unexpected Peaks
- Check if ads/intros affect data
- Verify the peak aligns with actual content
- Some peaks may be from repeated navigation rather than engagement

## Future Enhancements

Potential improvements:
- [ ] Adjustable threshold (1.5x, 2x, 2.5x)
- [ ] CSV export for batch editing
- [ ] Thumbnail extraction for each peak
- [ ] Video player integration with jump-to-peak
- [ ] Multi-language caption support
- [ ] Peak clustering (merge nearby peaks)
- [ ] Historical heatmap comparison

## Related Documentation

- [Main README](README.md) - Overall project documentation
- [LOGGING.md](LOGGING.md) - Log file formats and locations
- [QUALITY_EXPLAINED.md](QUALITY_EXPLAINED.md) - Video quality preservation

## Support

For issues or questions:
1. Check this documentation
2. Review the API endpoint at `/docs`
3. Check logs for error messages
4. Test with a known working video
