import subprocess
import sys

def download_video_ffmpeg(video_url: str, output_path: str):
    """
    Download a video from a direct URL using ffmpeg.
    Args:
        video_url: Direct URL to the video file (.mp4, .m3u8, etc.)
        output_path: Path to save the downloaded video
    """
    cmd = [
        "ffmpeg",
        "-i", video_url,
        "-c", "copy",
        output_path
    ]
    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python main.py <video_url> <output_path>")
        sys.exit(1)
    video_url = sys.argv[1]
    output_path = sys.argv[2]
    download_video_ffmpeg(video_url, output_path)