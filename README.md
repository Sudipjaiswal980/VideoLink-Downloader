# VideoLink
A starter Flask website for public TikTok videos. Uses yt-dlp; TikTok changes, region restrictions, and rate limits may prevent downloads. Not live-tested against TikTok. No guarantee of watermark-free files. Only download content you own or have permission to download; respect platform terms.
## Run locally
Install Python 3.11+, then in this folder:
```
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://localhost:5000. No domain required.
## Deploy
Use a Python-capable server with persistent process and temporary disk (not static hosting). Install requirements, then run `gunicorn --workers 2 --threads 2 --timeout 180 app:app` with PORT set by your host (gunicorn reads PORT). Use HTTPS via your host. Free tiers and limits vary. This is a prototype: before public launch add rate limiting, concurrency limits, resource isolation, request timeouts, abuse controls, monitoring and scheduled cleanup. Do not expose Flask development server publicly. Downloads are processed on the server and consume bandwidth. Some hosting providers prohibit download services. Check their terms.
HD uses best available combined MP4; SD prefers <=480p, falling back to <=720p. If no matching format exists download fails. No upscaling. Only single public TikTok videos, not slideshows, live or private content. Metadata extraction and downloads are separate requests. yt-dlp needs regular updates.
