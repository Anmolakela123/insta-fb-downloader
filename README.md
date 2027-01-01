# Insta FB Downloader — Free Website + Backend

Instagram / Facebook ke **public** Reel, Video aur Image ke liye free downloader.

> Sirf apna content ya permission wala content download karein.
> Private account/story ka login bypass isme nahi hai.

## Setup samjho

**Frontend (website) = GitHub Pages, free**
**Backend (download API) = Render, free**

GitHub Pages se direct Instagram/Facebook fetch nahi hota (CORS + login block),
isliye dono hisse chahiye. Dono ek hi GitHub repository se chalenge.

## Step 1: GitHub par sab upload karo

1. github.com → **New repository** → naam `insta-fb-downloader` → Public → Create.
2. **Add file → Upload files** → is folder ki **saari files** upload karo:
   `index.html`, `app.py`, `requirements.txt`, `render.yaml`, `README.md`
3. Commit karo.

## Step 2: Backend Render par live karo (free)

1. render.com par GitHub se login karo.
2. **New → Web Service** → apni `insta-fb-downloader` repository select karo.
3. Settings Render khud `render.yaml` se utha lega. Agar manually puche to:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app --timeout 60`
   - Plan: **Free**
4. Deploy hone ke baad tumhe ek URL milega, example:
   `https://insta-fb-downloader-api.onrender.com`
5. Us URL ko browser me kholo — `{"status":"ok",...}` dikhna chahiye.

## Step 3: Frontend ko backend se jodo

1. GitHub repository me `index.html` kholo → ✏️ Edit.
2. Ye line dhundo:
   ```js
   const API_BASE = "";
   ```
3. Apna Render URL dalo:
   ```js
   const API_BASE = "https://insta-fb-downloader-api.onrender.com";
   ```
4. Commit karo.

## Step 4: Website GitHub Pages par live karo

1. Repository → **Settings → Pages**.
2. Branch: `main`, Folder: `/ (root)` → Save.
3. 1-2 minute me website live:
   `https://TUMHARA-USERNAME.github.io/insta-fb-downloader/`

## Dhyan do

- Render free backend 15 minute khali rehne par so jata hai, pehli request
  me 30-50 second lag sakte hain. Ye normal hai.
- Story aksar login mangti hai, isliye public reel/post sabse reliably chalta hai.
- Instagram/Facebook system badalte rehte hain, kabhi download band ho to
  `requirements.txt` me yt-dlp update karke dobara deploy karna padta hai.
- Ek IP se 30 request/ghour ki limit lagayi gayi hai taaki koi misuse na kare.

## Files

- `index.html` — website (frontend)
- `app.py` — backend API (Python + Flask + yt-dlp, sirf public content)
- `requirements.txt` — backend ki libraries
- `render.yaml` — Render free deploy ki settings
- `README.md` — ye guide

## Apne computer par test

```bash
pip install -r requirements.txt
python app.py
# phir browser me: http://localhost:5000/health
```
