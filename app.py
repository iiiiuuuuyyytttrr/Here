import os
import uuid
import subprocess
from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)  # Frontend (GitHub Pages / Cloudflare) theke request allow korbe

DOWNLOAD_DIR = "/tmp/rrvd_downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def get_ytdlp_base_opts():
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }
    # Jodi Render-e YouTube bot block kore, cookies.txt file dile auto use korbe
    if os.path.exists("cookies.txt"):
        opts["cookiefile"] = "cookies.txt"
    return opts


@app.route("/", methods=["GET"])
def home():
    return jsonify({"status": "RRvd Backend Running on Render", "endpoints": ["/api/info", "/api/download", "/api/clip"]})


# 1. Video Info & All Available Qualities (MP4 + MP3)
@app.route("/api/info", methods=["POST"])
def video_info():
    data = request.get_json() or {}
    url = data.get("url", "").strip()
    if not url:
        return jsonify({"error": "Video URL missing"}), 400

    try:
        opts = get_ytdlp_base_opts()
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        formats_list = []
        seen_heights = set()

        for f in info.get("formats", []):
            vcodec = f.get("vcodec", "none")
            height = f.get("height")
            fps = f.get("fps") or 30
            ext = f.get("ext", "mp4")
            filesize = f.get("filesize") or f.get("filesize_approx") or 0

            if vcodec != "none" and height:
                label = f"{height}p60" if fps >= 50 else f"{height}p"
                if label not in seen_heights:
                    seen_heights.add(label)
                    formats_list.append({
                        "quality": label,
                        "height": height,
                        "ext": "mp4",
                        "size_mb": round(filesize / (1024 * 1024), 1) if filesize else None,
                        "type": "video"
                    })

        # Highest quality upore rakhbe
        formats_list.sort(key=lambda x: x["height"], reverse=True)

        # Audio options add kora
        formats_list.extend([
            {"quality": "MP3 320kbps", "height": 0, "ext": "mp3", "size_mb": None, "type": "audio"},
            {"quality": "MP3 128kbps", "height": 0, "ext": "mp3", "size_mb": None, "type": "audio"},
        ])

        return jsonify({
            "id": info.get("id"),
            "title": info.get("title"),
            "thumbnail": info.get("thumbnail"),
            "duration": info.get("duration", 0),
            "channel": info.get("uploader"),
            "formats": formats_list
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 2. Full Video / MP3 Download
@app.route("/api/download", methods=["GET"])
def download_media():
    url = request.args.get("url", "").strip()
    height = request.args.get("height", "720")
    media_type = request.args.get("type", "video")  # 'video' or 'audio'

    if not url:
        return jsonify({"error": "URL is required"}), 400

    file_id = str(uuid.uuid4())[:8]

    try:
        opts = get_ytdlp_base_opts()

        if media_type == "audio":
            output_template = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
            opts.update({
                "format": "bestaudio/best",
                "outtmpl": output_template,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
            })
import os
import uuid
from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

DOWNLOAD_DIR = "/tmp/rrvd_downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def get_ytdlp_base_opts():
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "nocheckcertificate": True,
    }
    if os.path.exists("cookies.txt"):
        opts["cookiefile"] = "cookies.txt"
    return opts


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "RRvd Backend Running on Render",
        "endpoints": ["/api/info", "/api/download", "/api/clip"]
    })


@app.route("/api/info", methods=["POST"])
def video_info():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "Video URL missing"}), 400

    try:
        opts = get_ytdlp_base_opts()
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)

        formats_list = []
        seen_heights = set()

        for f in info.get("formats", []):
            vcodec = f.get("vcodec", "none")
            height = f.get("height")
            fps = f.get("fps") or 30
            filesize = f.get("filesize") or f.get("filesize_approx") or 0

            if vcodec != "none" and height:
                label = f"{height}p60" if fps >= 50 else f"{height}p"
                if label not in seen_heights:
                    seen_heights.add(label)
                    formats_list.append({
                        "quality": label,
                        "height": height,
                        "ext": "mp4",
                        "size_mb": round(filesize / (1024 * 1024), 1) if filesize else None,
                        "type": "video"
                    })

        formats_list.sort(key=lambda x: x["height"], reverse=True)
        formats_list.extend([
            {"quality": "MP3 320kbps", "height": 0, "ext": "mp3", "size_mb": None, "type": "audio"},
            {"quality": "MP3 128kbps", "height": 0, "ext": "mp3", "size_mb": None, "type": "audio"},
        ])

        return jsonify({
            "id": info.get("id"),
            "title": info.get("title"),
            "thumbnail": info.get("thumbnail"),
            "duration": info.get("duration", 0),
            "channel": info.get("uploader"),
            "formats": formats_list
        })

    except Exception as e:
        return jsonify({"error": f"Info error: {str(e)}"}), 500


@app.route("/api/download", methods=["GET"])
def download_media():
    url = (request.args.get("url") or "").strip()
    height = (request.args.get("height") or "720").strip()
    media_type = (request.args.get("type") or "video").strip()

    if not url:
        return jsonify({"error": "URL is required"}), 400

    file_id = str(uuid.uuid4())[:8]

    try:
        opts = get_ytdlp_base_opts()

        if media_type == "audio":
            out_tmpl = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
            final_path = os.path.join(DOWNLOAD_DIR, f"{file_id}.mp3")
            opts.update({
                "format": "bestaudio/best",
                "outtmpl": out_tmpl,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
            })
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            download_name = f"RRvd_Audio_{file_id}.mp3"
        else:
            final_path = os.path.join(DOWNLOAD_DIR, f"{file_id}.mp4")
            opts.update({
                "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",
                "merge_output_format": "mp4",
                "outtmpl": final_path,
            })
            with yt_dlp.YoutubeDL(opts) as ydl:
                ydl.download([url])
            download_name = f"RRvd_{height}p_{file_id}.mp4"

        if not os.path.exists(final_path):
            return jsonify({"error": "File generate hoyni (YouTube bot block ba format restriction thakte pare)."}), 500

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(final_path):
                    os.remove(final_path)
            except Exception:
                pass
            return response

        return send_file(final_path, as_attachment=True, download_name=download_name)

    except Exception as e:
        return jsonify({"error": f"Download error: {str(e)}"}), 500


@app.route("/api/clip", methods=["GET"])
def clip_video():
    url = (request.args.get("url") or "").strip()
    start_time = (request.args.get("start") or "00:00:00").strip()
    end_time = (request.args.get("end") or "00:00:30").strip()
    height = (request.args.get("height") or "720").strip()

    if not url:
        return jsonify({"error": "URL is required"}), 400

    file_id = str(uuid.uuid4())[:8]
    final_path = os.path.join(DOWNLOAD_DIR, f"clip_{file_id}.mp4")

    try:
        s_sec = time_to_sec(start_time)
        e_sec = time_to_sec(end_time)
        if e_sec <= s_sec:
            e_sec = s_sec + 15

        opts = get_ytdlp_base_opts()
        opts.update({
            "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",
            "merge_output_format": "mp4",
            "outtmpl": final_path,
            "download_ranges": yt_dlp.utils.download_range_func(None, [(s_sec, e_sec)]),
            "force_keyframes_at_cuts": True,
        })

        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        if not os.path.exists(final_path):
            return jsonify({"error": "Clip file generate hoyni."}), 500

        @after_this_request
        def cleanup(response):
            try:
                if os.path.exists(final_path):
                    os.remove(final_path)
            except Exception:
                pass
            return response

        return send_file(final_path, as_attachment=True, download_name=f"RRvd_Clip_{file_id}.mp4")

    except Exception as e:
        return jsonify({"error": f"Clip error: {str(e)}"}), 500


def time_to_sec(t_str):
    parts = [float(p) for p in str(t_str).split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return float(parts[0])


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)
00 + parts[1] * 60 + parts[2]
    elif len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return float(parts[0])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
