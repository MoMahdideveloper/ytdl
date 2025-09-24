import os
import shutil
import tempfile
from typing import List, Tuple

from flask import (
    Flask,
    after_this_request,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
import yt_dlp

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "change-me")


def _filter_formats(formats: List[dict]) -> List[Tuple[str, str]]:
    """Return a simplified list of (format_id, description) tuples."""
    cleaned = []
    seen_ids = set()
    for fmt in formats:
        fmt_id = fmt.get("format_id")
        if not fmt_id or fmt_id in seen_ids:
            continue
        seen_ids.add(fmt_id)
        resolution = (
            fmt.get("resolution")
            or (f"{fmt.get('width')}x{fmt.get('height')}" if fmt.get("width") else "audio")
        )
        fmt_type = "video" if fmt.get("vcodec") != "none" else "audio"
        abr = fmt.get("abr")
        description_parts = [fmt_id, fmt_type]
        if resolution and resolution != "audio":
            description_parts.append(resolution)
        if abr:
            description_parts.append(f"{abr}kbps")
        if fmt.get("filesize"):
            size_mb = fmt["filesize"] / (1024 * 1024)
            description_parts.append(f"{size_mb:.1f} MB")
        elif fmt.get("filesize_approx"):
            size_mb = fmt["filesize_approx"] / (1024 * 1024)
            description_parts.append(f"~{size_mb:.1f} MB")
        description_parts.append(fmt.get("ext"))
        cleaned.append((fmt_id, " | ".join(filter(None, description_parts))))
    return cleaned


def _format_duration(duration: int | None) -> str | None:
    if duration is None:
        return None
    minutes, seconds = divmod(duration, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:d}:{seconds:02d}"


@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    url = request.form.get("url", "").strip()
    if not url:
        flash("Please provide a YouTube URL.")
        return redirect(url_for("index"))

    ydl_opts = {
        "skip_download": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception as exc:  # yt_dlp raises a wide variety of exceptions
        flash(f"Failed to retrieve video information: {exc}")
        return redirect(url_for("index"))

    video_data = {
        "title": info.get("title", "Unknown title"),
        "thumbnail": info.get("thumbnail"),
        "uploader": info.get("uploader"),
        "duration": _format_duration(info.get("duration")),
        "webpage_url": info.get("webpage_url", url),
        "formats": _filter_formats(info.get("formats", [])),
    }

    if not video_data["formats"]:
        flash("No downloadable formats were found for this video.")
        return redirect(url_for("index"))

    return render_template("index.html", video=video_data, original_url=url)


@app.route("/download", methods=["POST"])
def download():
    url = request.form.get("url", "").strip()
    format_id = request.form.get("format_id", "").strip()
    if not url or not format_id:
        flash("Missing video URL or format selection.")
        return redirect(url_for("index"))

    temp_dir = tempfile.mkdtemp(prefix="ytdl-")
    ydl_opts = {
        "format": format_id,
        "outtmpl": os.path.join(temp_dir, "%(title)s.%(ext)s"),
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except Exception as exc:
        shutil.rmtree(temp_dir, ignore_errors=True)
        flash(f"Download failed: {exc}")
        return redirect(url_for("index"))

    filepath = None
    requested = info.get("requested_downloads") or []
    if requested:
        filepath = requested[0].get("filepath")
    if not filepath and info.get("_filename"):
        filepath = info["_filename"]
    if not filepath:
        filepath = next(iter(info.get("requested_formats") or []), {}).get("filepath")
    if not filepath:
        candidates = [os.path.join(temp_dir, f) for f in os.listdir(temp_dir)]
        if candidates:
            filepath = candidates[0]

    if not filepath or not os.path.exists(filepath):
        shutil.rmtree(temp_dir, ignore_errors=True)
        flash("Could not locate the downloaded file.")
        return redirect(url_for("index"))

    filename = os.path.basename(filepath)

    @after_this_request
    def cleanup(response):
        shutil.rmtree(temp_dir, ignore_errors=True)
        return response

    return send_file(filepath, as_attachment=True, download_name=filename)


if __name__ == "__main__":
    app.run(debug=True)
