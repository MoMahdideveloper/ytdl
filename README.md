# YouTube Converter & Downloader

This project is a lightweight web interface built with Flask and [yt-dlp](https://github.com/yt-dlp/yt-dlp) that lets you download YouTube videos either as MP4 video files or as audio-only tracks.

## Features

- Paste any public YouTube link and choose between video (MP4) or audio-only download modes.
- Downloads are processed on demand via `yt-dlp` with playlist downloading disabled by default.
- Clean, responsive interface with helpful error messaging when downloads fail.

## Getting started

### Requirements

- Python 3.9+
- `ffmpeg` (optional, only required if you want to enable additional format conversions beyond the defaults)

### Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Running the development server

```bash
flask --app app run --debug
```

Then open http://127.0.0.1:5000/ in your browser.

## Configuration

The Flask session secret can be set via the `FLASK_SECRET_KEY` environment variable:

```bash
export FLASK_SECRET_KEY="a-very-secret-value"
```

## Notes

- The application keeps downloads in memory and streams them back to the browser; nothing is saved to disk permanently.
- `yt-dlp` respects YouTube's rate limits and may fail if the URL is invalid or private. Those errors are surfaced in the interface as flash messages.
