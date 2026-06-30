# TuneFetch

A simple command-line tool to download high-quality MP3 audio from YouTube videos or playlists.

## Features

- Download audio from a single video, multiple videos, or an entire playlist
- Load URLs from a text file
- Up to 320kbps MP3 output with embedded metadata
- Skips failed downloads instead of stopping the whole batch

## Requirements

- Python 3.9+
- [ffmpeg](https://ffmpeg.org/download.html) installed and available on your PATH

## Installation

```bash
pip install yt-dlp
```

## Usage

```bash
# Single video
python download_audio.py "https://www.youtube.com/watch?v=VIDEO_ID"

# Playlist
python download_audio.py "https://www.youtube.com/playlist?list=PLAYLIST_ID"

# Multiple URLs
python download_audio.py URL1 URL2 URL3

# From a text file (one URL per line)
python download_audio.py --file urls.txt

# Custom output folder and quality
python download_audio.py URL --output ./music --quality 320
```

## Options

| Flag              | Description                               | Default       |
| ----------------- | ----------------------------------------- | ------------- |
| `--output`, `-o`  | Output directory                          | `./downloads` |
| `--quality`, `-q` | Audio bitrate: `320`, `256`, `192`, `128` | `320`         |
| `--file`, `-f`    | Path to a text file of URLs               | —             |

## Note

Only download content you own, that's public domain, or that's licensed for download. Downloading copyrighted content may violate YouTube's Terms of Service.
