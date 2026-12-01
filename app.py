import os
import uuid
from flask import Flask, request, jsonify, send_file, after_this_request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

DOWNLOAD_DIR = "/tmp/rrvd_downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def base_opts():
    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "nocheckcertificate": True,
        "geo_bypass": True,
        # পরিবর্তন ১: Render সার্ভারের জন্য android ও tv ক্লায়েন্ট যুক্ত করা হয়েছে
        "extractor_args": {
            "youtube": {
                "player_client": ["android", "tv", "web"]
            }
        },
    }
    # পরিবর্তন ২: cookies.txt ফাইল থাকলে অটোমেটিক ব্যবহার করবে
    if os.path.exists("cookies.txt"):
        opts["cookiefile"] = "cookies.txt"
    return opts


@app.route("/", methods=["GET"])
def index():
    return jsonify({"ok": True, "service": "RRvd Backend"}), 200


@app.route("/api/info", methods=["POST"])
def info_api():
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "URL required"}), 400
    try:
        with yt_dlp.YoutubeDL(base_opts()) as ydl:
            info = ydl.extract_info(url, download=False)

        formats = []
        seen = set()
        for f in info.get("formats", []):
            h = f.get("height")
            vcodec = f.get("vcodec", "none")
            fps = f.get("fps") or 30
            if vcodec != "none" and h:
                label = f"{h}p60" if fps >= 50 else f"{h}p"
                if label not in seen:
                    seen.add(label)
                    formats.append({
                        "quality": label,
                        "height": h,
                        "ext": "mp4",
                        "type": "video"
                    })

        formats.sort(key=lambda x: x["height"], reverse=True)
        formats.extend([
            {"quality": "MP3 320kbps", "height": 0, "ext": "mp3", "type": "audio"},
            {"quality": "MP3 128kbps", "height": 0, "ext": "mp3", "type": "audio"},
        ])

        return jsonify({
            "title": info.get("title"),
            "thumbnail": info.get("thumbnail"),
            "duration": info.get("duration", 0),
            "formats": formats
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/download", methods=["GET"])
def download_api():
    url = (request.args.get("url") or "").strip()
    height = (request.args.get("height") or "720").strip()
    mtype = (request.args.get("type") or "video").strip()
    if not url:
        return jsonify({"error": "URL required"}), 400

    fid = str(uuid.uuid4())[:8]
    try:
        opts = base_opts()
        if mtype == "audio":
            out_tmpl = os.path.join(DOWNLOAD_DIR, f"{fid}.%(ext)s")
            final_path = os.path.join(DOWNLOAD_DIR, f"{fid}.mp3")
            opts.update({
                "format": "bestaudio/best",
                "outtmpl": out_tmpl,
                "postprocessors": [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "192",
                }],
            })
            dl_name = f"RRvd_{fid}.mp3"
        else:
            final_path = os.path.join(DOWNLOAD_DIR, f"{fid}.mp4")
            opts.update({
                "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",
                "merge_output_format": "mp4",
                "outtmpl": final_path,
            })
            dl_name = f"RRvd_{height}p_{fid}.mp4"

        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        if not os.path.exists(final_path):
            return jsonify({"error": "Output file not created"}), 500

        @after_this_request
        def remove_file(resp):
            try:
                if os.path.exists(final_path):
                    os.remove(final_path)
            except Exception:
                pass
            return resp

        return send_file(final_path, as_attachment=True, download_name=dl_name)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/clip", methods=["GET"])
def clip_api():
    url = (request.args.get("url") or "").strip()
    start = to_sec(request.args.get("start") or "00:00:00")
    end = to_sec(request.args.get("end") or "00:00:30")
    height = (request.args.get("height") or "720").strip()
    if end <= start:
        end = start + 15
    if not url:
        return jsonify({"error": "URL required"}), 400

    fid = str(uuid.uuid4())[:8]
    final_path = os.path.join(DOWNLOAD_DIR, f"clip_{fid}.mp4")
    try:
        opts = base_opts()
        opts.update({
            "format": f"bestvideo[height<={height}]+bestaudio/best[height<={height}]/best",
            "merge_output_format": "mp4",
            "outtmpl": final_path,
            "download_ranges": yt_dlp.utils.download_range_func(None, [(start, end)]),
            "force_keyframes_at_cuts": True,
        })
        with yt_dlp.YoutubeDL(opts) as ydl:
            ydl.download([url])

        if not os.path.exists(final_path):
            return jsonify({"error": "Clip file not created"}), 500

        @after_this_request
        def remove_file(resp):
            try:
                if os.path.exists(final_path):
                    os.remove(final_path)
            except Exception:
                pass
            return resp

        return send_file(final_path, as_attachment=True, download_name=f"RRvd_Clip_{fid}.mp4")
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def to_sec(val):
    parts = [float(x) for x in str(val).split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return float(parts[0])


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
