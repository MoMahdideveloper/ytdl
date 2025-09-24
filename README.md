# YouTube Converter & Downloader

This project is a minimal Flask web application that wraps [`yt-dlp`](https://github.com/yt-dlp/yt-dlp) to let users inspect and download video or audio formats from YouTube.

## Features

- Paste a YouTube URL to fetch metadata and list the available formats.
- Download any format reported by `yt-dlp`, including audio-only options.
- Temporary downloads are cleaned up automatically after every request.
- Simple responsive UI built with plain HTML and CSS.

## Requirements

- Python 3.10+
- `ffmpeg` (optional but recommended by `yt-dlp` for muxing/format conversion)

Install Python dependencies:

```bash
pip install -r requirements.txt
```

## Running the app

```bash
export FLASK_APP=app.py
flask run --reload
```

Then open <http://127.0.0.1:5000/> in your browser.

## Notes

- Downloads are stored in a temporary directory and removed once the response is sent.
- Large downloads can take a while; the browser will start the download automatically once the file is ready.
