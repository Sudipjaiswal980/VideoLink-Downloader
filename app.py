from flask import Flask, request, jsonify, send_file, render_template, after_this_request
from urllib.parse import urlparse
import yt_dlp, tempfile, os, shutil, re, time
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 4096

def valid_url(raw):
    u = urlparse(raw.strip())
    if u.scheme != 'https' or u.username or u.password or u.port not in (None,443):
        raise ValueError('Use an HTTPS TikTok link.')
    if u.hostname not in ('www.tiktok.com','tiktok.com','vm.tiktok.com','vt.tiktok.com','m.tiktok.com'):
        raise ValueError('Only TikTok links are supported.')
    if not u.path or u.path == '/':
        raise ValueError('Paste a video link.')
    return raw.strip()

def options():
    return {'quiet': True, 'no_warnings': True, 'noplaylist': True,
            'socket_timeout': 20, 'retries': 1, 'max_filesize': 150*1024*1024,
            'format_sort': ['res', 'tbr'], 'format_sort_force': True,
            'match_filter': yt_dlp.utils.match_filter_func('!is_live')}

def info_for(url):
    with yt_dlp.YoutubeDL(options()) as y:
        info = y.extract_info(url, download=False)
    if not info or info.get('_type') in ('playlist','multi_video') or info.get('is_live'):
        raise ValueError('Only individual public videos are supported.')
    if not str(info.get('extractor_key','')).lower().startswith('tiktok'):
        raise ValueError('Not a TikTok video.')
    return info

@app.get('/')
def home():
    return render_template('index.html')

@app.post('/api/info')
def info():
    try:
        url = valid_url((request.get_json(silent=True) or {}).get('url',''))
        data = info_for(url)
        heights = sorted({f.get('height') for f in data.get('formats',[]) if f.get('height') and f.get('vcodec') != 'none'})
        return jsonify(title=data.get('title','TikTok video'), thumbnail=data.get('thumbnail'), duration=data.get('duration'), heights=heights)
    except Exception:
        return jsonify(error='Video could not be accessed. Check the public link and try again.'), 400

@app.post('/download')
def download():
    folder = None
    try:
        url = valid_url(request.form.get('url',''))
        quality = request.form.get('quality','hd')
        if quality not in ('hd','sd'): raise ValueError()
        # SD is capped at 480p; HD uses the best available MP4 video.
        fmt = 'best[ext=mp4][height<=480]/best[ext=mp4][height<=720]' if quality == 'sd' else 'best[ext=mp4]'
        folder = tempfile.mkdtemp(prefix='tiktok-')
        opts = options()
        opts.update({'format': fmt, 'outtmpl': os.path.join(folder,'video.%(ext)s')})
        with yt_dlp.YoutubeDL(opts) as y:
            data = y.extract_info(url, download=True)
        if not data or not str(data.get('extractor_key','')).lower().startswith('tiktok'):
            raise ValueError()
        path = os.path.join(folder,'video.mp4')
        if not os.path.isfile(path): raise ValueError()
        response = send_file(path, as_attachment=True, download_name='tiktok-'+quality+'.mp4', mimetype='video/mp4')
        response.call_on_close(lambda: shutil.rmtree(folder, ignore_errors=True))
        response.headers['Cache-Control'] = 'no-store'
        return response
    except Exception:
        if folder: shutil.rmtree(folder, ignore_errors=True)
        return 'Download failed or this quality is unavailable. Return to the homepage and try again.', 400

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)))
