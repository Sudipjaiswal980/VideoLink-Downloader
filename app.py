from flask import Flask, request, jsonify, send_file, render_template
from urllib.parse import urlparse
import yt_dlp, tempfile, os, shutil, re
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 4096

def valid_url(raw):
    if not isinstance(raw, str): raise ValueError('Invalid link')
    u = urlparse(raw.strip())
    if u.scheme != 'https' or u.username or u.password or u.port not in (None, 443): raise ValueError('Invalid link')
    if u.hostname not in ('www.tiktok.com','tiktok.com','vm.tiktok.com','vt.tiktok.com','m.tiktok.com') or u.path == '/': raise ValueError('Invalid link')
    return raw.strip()

def options():
    return {'quiet': True, 'no_warnings': True, 'noplaylist': True, 'socket_timeout': 20, 'retries': 1, 'max_filesize': 150*1024*1024, 'match_filter': yt_dlp.utils.match_filter_func('!is_live')}

def info_for(url):
    with yt_dlp.YoutubeDL(options()) as y:
        data = y.extract_info(url, download=False)
    if not data or data.get('_type') in ('playlist','multi_video') or data.get('is_live') or not str(data.get('extractor_key','')).lower().startswith('tiktok'): raise ValueError('Unsupported video')
    return data

def choices(data):
    best = {}
    for f in data.get('formats', []):
        h = f.get('height'); fid = str(f.get('format_id',''))
        if not isinstance(h, int) or h <= 0 or f.get('ext') != 'mp4' or f.get('vcodec') == 'none' or not re.fullmatch(r'[A-Za-z0-9_.-]+', fid) or not f.get('url'): continue
        size = f.get('filesize') or f.get('filesize_approx')
        if size and size > 150*1024*1024: continue
        score = (f.get('tbr') or f.get('vbr') or 0, size or 0)
        if h not in best or score > best[h][0]: best[h] = (score, {'id':fid,'height':h,'width':f.get('width'),'size':size,'estimated':not bool(f.get('filesize')),'bitrate':f.get('tbr')})
    return [best[h][1] for h in sorted(best, reverse=True)]

@app.get('/')
def home(): return render_template('index.html')

@app.post('/api/info')
def info():
    try:
        url = valid_url((request.get_json(silent=True) or {}).get('url',''))
        data = info_for(url)
        return jsonify(title=data.get('title','TikTok video'), thumbnail=data.get('thumbnail'), formats=choices(data))
    except Exception:
        return jsonify(error='Video unavailable. Check the public TikTok link and try again.'), 400

@app.post('/download')
def download():
    folder = None
    try:
        url = valid_url(request.form.get('url',''))
        fid = request.form.get('format_id','')
        data = info_for(url)
        selected = next((f for f in choices(data) if f['id'] == fid), None)
        if not selected: raise ValueError('Quality unavailable')
        folder = tempfile.mkdtemp(prefix='tiktok-')
        opts = options(); opts.update({'format': fid, 'outtmpl': os.path.join(folder,'video.%(ext)s')})
        with yt_dlp.YoutubeDL(opts) as y:
            result = y.extract_info(url, download=True)
        if not result or not str(result.get('extractor_key','')).lower().startswith('tiktok'): raise ValueError('Unsupported video')
        path = os.path.join(folder,'video.mp4')
        if not os.path.isfile(path): raise ValueError('Download failed')
        response = send_file(path, as_attachment=True, download_name=f"tiktok-{selected['height']}p.mp4", mimetype='video/mp4')
        response.direct_passthrough = False
        response.call_on_close(lambda: shutil.rmtree(folder, ignore_errors=True))
        response.headers['Cache-Control'] = 'no-store'
        return response
    except Exception:
        if folder: shutil.rmtree(folder, ignore_errors=True)
        return 'Download failed or quality unavailable. Return to the homepage and try again.', 400

if __name__ == '__main__': app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
