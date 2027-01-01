"""
All Downloader - Backend API
Sirf PUBLIC Instagram / Facebook / YouTube / Pinterest content ke liye.
Private account, private story, ya login bypass isme NAHI hai.
Sirf apna content ya permission wala content download karein.
"""
import os
import time
from collections import defaultdict
from urllib.parse import urlparse

from flask import Flask, jsonify, request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
# GitHub Pages se call allow karne ke liye. Live hone ke baad
# apni site tak restrict kar sakte ho, example:
# CORS(app, origins=["https://USERNAME.github.io"])
CORS(app)

ALLOWED_HOSTS = {
    "instagram.com", "www.instagram.com",
    "facebook.com", "www.facebook.com", "m.facebook.com",
    "fb.watch", "www.fb.watch",
    "youtube.com", "www.youtube.com", "m.youtube.com",
    "youtu.be", "www.youtu.be",
    "pinterest.com", "www.pinterest.com", "in.pinterest.com",
    "pin.it", "www.pin.it",
}

# Simple rate limit: ek IP se 30 request / ghanta
_hits = defaultdict(list)

def rate_limited(ip):
    now = time.time()
    _hits[ip] = [t for t in _hits[ip] if now - t < 3600]
    if len(_hits[ip]) >= 30:
        return True
    _hits[ip].append(now)
    return False

def platform_of(host):
    if "instagram" in host:
        return "instagram"
    if "youtube" in host or "youtu.be" in host:
        return "youtube"
    if "pinterest" in host or "pin.it" in host:
        return "pinterest"
    return "facebook"

@app.get("/")
def home():
    return jsonify(status="ok", message="Insta FB Downloader API chal raha hai",
                   usage="/api/download?url=PUBLIC_LINK")

@app.get("/health")
def health():
    return jsonify(status="ok")

@app.get("/api/download")
def download():
    if rate_limited(request.remote_addr or "unknown"):
        return jsonify(error="Bahut zyada request ho gayi, 1 ghante baad try karo."), 429

    url = (request.args.get("url") or "").strip()
    if not url:
        return jsonify(error="Link paste karo."), 400

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_HOSTS:
        return jsonify(error="Sirf Instagram, Facebook, YouTube ya Pinterest ka sahi public link chalega."), 400

    opts = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 20,
        "format": "best[ext=mp4]/best",
        # Cookies / login jaanbujh kar nahi lagaye gaye hain:
        # private content download karna is tool ka kaam nahi hai.
    }

    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url, download=False)
    except Exception:
        return jsonify(
            error="Ye link download nahi ho paya. Ho sakta hai post private ho, "
                  "login mang raha ho, ya link galat ho. Sirf public reel/post try karo."
        ), 422

    if info.get("entries"):  # carousel / playlist ka pehla item
        entries = [e for e in info["entries"] if e]
        if not entries:
            return jsonify(error="Is link me koi media nahi mila."), 422
        info = entries[0]

    media_url = info.get("url")
    if not media_url and info.get("formats"):
        usable = [f for f in info["formats"] if f.get("url")]
        if usable:
            media_url = usable[-1]["url"]
    if not media_url:
        return jsonify(error="Download link nahi mila, dusra public link try karo."), 422

    ext = (info.get("ext") or "").lower()
    is_video = ext in ("mp4", "mov", "webm") or bool(info.get("vcodec") not in (None, "none"))

    return jsonify(
        platform=platform_of(host),
        type="video" if is_video else "image",
        title=info.get("title") or "",
        thumbnail=info.get("thumbnail") or "",
        url=media_url,
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
