import yt_dlp
import subprocess

def get_twitter_video_urls(tweet_url):
    ydl_opts = {
        'quiet': True,
        'skip_download': True,
        'format': 'best',
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(tweet_url, download=False)
        video_urls = []
        if info.get('_type') == 'playlist' and 'entries' in info:
            for entry in info['entries']:
                if 'formats' in entry:
                    best_format = max(
                        (f for f in entry['formats'] if f.get('url') and f.get('ext') == 'mp4'),
                        key=lambda f: f.get('height', 0),
                        default=None
                    )
                    if best_format:
                        video_urls.append(best_format['url'])
                elif 'url' in entry:
                    video_urls.append(entry['url'])
        elif 'formats' in info:
            best_format = max(
                (f for f in info['formats'] if f.get('url') and f.get('ext') == 'mp4'),
                key=lambda f: f.get('height', 0),
                default=None
            )
            if best_format:
                video_urls.append(best_format['url'])
        elif 'url' in info:
            video_urls.append(info['url'])
        return video_urls

def download_video_ffmpeg(video_url: str, output_path: str):
    cmd = [
        "ffmpeg",
        "-i", video_url,
        "-c", "copy",
        output_path
    ]
    print(f"Running: {' '.join(cmd)}")
    subprocess.run(cmd, check=True)

if __name__ == "__main__":
    tweet_url = "https://x.com/JomboyMedia/status/1975027273595253236"
    video_urls = get_twitter_video_urls(tweet_url)
    for idx, url in enumerate(video_urls, 1):
        output_file = f"output_{idx}.mp4"
        print(f"Downloading video {idx} to {output_file}")
        download_video_ffmpeg(url, output_file)