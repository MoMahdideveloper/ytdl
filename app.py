import os
from io import BytesIO
from tempfile import TemporaryDirectory

from flask import Flask, flash, redirect, render_template, request, send_file, url_for
import yt_dlp

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "change-me")


def build_downloader_opts(download_dir: str, download_type: str) -> dict:
    """Return yt_dlp options for the requested download type."""
    base_outtmpl = os.path.join(download_dir, "%(title)s.%(ext)s")

    if download_type == "audio":
        return {
            "format": "bestaudio/best",
            "outtmpl": base_outtmpl,
            "noplaylist": True,
        }

    return {
        "format": "bv*[ext=mp4]+ba/best[ext=mp4]/best",
        "outtmpl": base_outtmpl,
        "noplaylist": True,
        "merge_output_format": "mp4",
    }


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        url = request.form.get("url", "").strip()
        download_type = request.form.get("download_type", "video")

        if not url:
            flash("Please provide a YouTube URL.", "error")
            return redirect(url_for("index"))

        try:
            with TemporaryDirectory() as tmpdir:
                ydl_opts = build_downloader_opts(tmpdir, download_type)

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = ydl.extract_info(url, download=True)

                download_path = _resolve_download_path(info)
                filename = os.path.basename(download_path)

                with open(download_path, "rb") as downloaded_file:
                    data = BytesIO(downloaded_file.read())

                data.seek(0)
                mime_type = _guess_mime_type(download_type, info)
                return send_file(
                    data,
                    as_attachment=True,
                    download_name=filename,
                    mimetype=mime_type,
                )
        except yt_dlp.utils.DownloadError as exc:
            flash(f"Unable to download the requested media: {exc}", "error")
        except Exception as exc:  # pragma: no cover - guard for unexpected errors
            flash(f"Unexpected error: {exc}", "error")

        return redirect(url_for("index"))

    return render_template("index.html")


def _resolve_download_path(info_dict: dict) -> str:
    """Return the downloaded file path from yt_dlp's info dictionary."""
    requested_downloads = info_dict.get("requested_downloads") or []
    for item in requested_downloads:
        filepath = item.get("filepath")
        if filepath:
            return filepath

    return info_dict["_filename"]


def _guess_mime_type(download_type: str, info_dict: dict) -> str:
    """Heuristic to guess a reasonable MIME type for the response."""
    if download_type == "audio":
        ext = info_dict.get("ext", "m4a").lower()
        return f"audio/{'mpeg' if ext == 'mp3' else ext}"

    ext = info_dict.get("ext", "mp4").lower()
    return f"video/{'mp4' if ext in {'mp4', 'm4v'} else ext}"


if __name__ == "__main__":
    app.run(debug=True)
