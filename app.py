"""
All Downloader - Backend API
Sirf PUBLIC Instagram / Facebook / YouTube / Pinterest content ke liye.
Private account, private story, ya login bypass isme NAHI hai.
Sirf apna content ya permission wala content download karein.
"""
import html as html_lib
import os
import re
import time
import urllib.request
from collections import defaultdict
from urllib.parse import urlparse

from flask import Flask, jsonify, request
from flask_cors import CORS
import yt_dlp

app = Flask(__name__)
CORS(app)

# Simple rate limit: ek IP se 50 request / ghanta
_hits = defaultdict(list)

def rate_limited(ip):
    now = time.time()
    _hits[ip] = [t for t in _hits[ip] if now - t < 3600]
    if len(_hits[ip]) >= 50:
        return True
    _hits[ip].append(now)
    return False

def platform_of(host):
    if host == "instagram.com" or host.endswith(".instagram.com"):
        return "instagram"
    if host in ("youtube.com", "youtu.be") or host.endswith(".youtube.com"):
        return "youtube"
    if host == "pin.it" or host.endswith(".pin.it") or ".pinterest." in host or host.startswith("pinterest."):
        return "pinterest"
    if host in ("facebook.com", "fb.watch") or host.endswith(".facebook.com"):
        return "facebook"
    return None

def extract_with_ytdlp(url, platform):
    """Ek ke baad ek tareeka try karo. YouTube server IP ko bot-block
    karta hai, lekin kuch player clients phir bhi chal jate hain."""
    attempts = [{}]
    if platform == "youtube":
        attempts = [
            {"extractor_args": {"youtube": {"player_client": ["android_vr"]}}},
            {"extractor_args": {"youtube": {"player_client": ["android"]}}},
            {"extractor_args": {"youtube": {"player_client": ["ios"]}}},
            {"extractor_args": {"youtube": {"player_client": ["mweb"]}}},
            {},
        ]
    last_error = None
    for extra in attempts:
        for fmt in ("best[ext=mp4]/best", "best"):
            opts = {
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "socket_timeout": 20,
                "format": fmt,
                # Cookies / login jaanbujh kar nahi lagaye gaye hain:
                # private content download karna is tool ka kaam nahi hai.
            }
            opts.update(extra)
            try:
                with yt_dlp.YoutubeDL(opts) as ydl:
                    info = ydl.extract_info(url, download=False)
                if info:
                    return info
            except Exception as e:  # agla tareeka try karo
                last_error = e
                # Format wali galti par dusra format, warna agla client
                if "format is not available" not in str(e).lower():
                    break
    raise last_error or RuntimeError("extract failed")

def pinterest_fallback(url):
    """Pinterest ke image pins me yt-dlp ko video format nahi milta.
    Public pin page ke og:image / og:video meta se media nikalo."""
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/120.0 Mobile Safari/537.36",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        page = resp.read().decode("utf-8", "ignore")

    def meta(prop):
        m = (re.search(rf'property="{prop}"[^>]*content="([^"]+)"', page)
             or re.search(rf'content="([^"]+)"[^>]*property="{prop}"', page))
        return html_lib.unescape(m.group(1)) if m else None

    video = meta("og:video") or meta("og:video:url")
    image = meta("og:image")
    title = meta("og:title") or ""
    if video:
        return {"type": "video", "url": video, "thumbnail": image or "", "title": title}
    if image:
        # Chhoti thumbnail ki jagah bada size try karo
        big = re.sub(r"i\.pinimg\.com/\d+x/", "i.pinimg.com/originals/", image)
        return {"type": "image", "url": big, "thumbnail": image, "title": title}
    return None

@app.get("/")
def home():
    return jsonify(status="ok", message="All Downloader API chal raha hai",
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
    platform = platform_of(host)
    if parsed.scheme != "https" or not platform:
        return jsonify(error="Sirf Instagram, Facebook, YouTube ya Pinterest ka sahi public link chalega."), 400

    try:
        info = extract_with_ytdlp(url, platform)
    except Exception:
        info = None
        if platform == "pinterest":
            try:
                pin = pinterest_fallback(url)
            except Exception:
                pin = None
            if pin:
                return jsonify(platform=platform, **pin)
        return jsonify(
            error="Ye link download nahi ho paya. Ho sakta hai post private ho, "
                  "platform ne server ko kuch der ke liye block kiya ho, ya link galat ho. "
                  "Thodi der baad dobara try karo."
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
        platform=platform,
        type="video" if is_video else "image",
        title=info.get("title") or "",
        thumbnail=info.get("thumbnail") or "",
        url=media_url,
    )

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
