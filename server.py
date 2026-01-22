import os
import json
import tempfile
import shutil
import re
import urllib.request
import urllib.parse
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import yt_dlp
import webvtt

PORT = 5555
WINDOW = 30

# ---------------- Utils ----------------

def ts_to_sec(ts):
    h, m, s = ts.split(':')
    return int(h)*3600 + int(m)*60 + float(s)

def clean(t):
    t = re.sub(r'\[.*?\]', '', t)
    return re.sub(r'\s+', ' ', t).strip()

def remove_duplicates(texts):
    """Remove sequential overlapping duplicates from subtitle texts."""
    if not texts:
        return ""

    result_words = texts[0].lower().split()

    for i in range(1, len(texts)):
        curr_words = texts[i].lower().split()

        # Find overlap between end of result and start of current
        max_overlap = 0
        min_len = min(len(result_words), len(curr_words))

        for j in range(1, min_len + 1):
            if result_words[-j:] == curr_words[:j]:
                max_overlap = j

        # Add only non-overlapping part
        if max_overlap > 0:
            result_words.extend(curr_words[max_overlap:])
        else:
            result_words.extend(curr_words)

    return ' '.join(result_words)

def translate_to_korean(text):
    """Translate text to Korean using Google Translate API."""
    try:
        url = "https://translate.googleapis.com/translate_a/single"
        params = urllib.parse.urlencode({
            'client': 'gtx',
            'sl': 'en',
            'tl': 'ko',
            'dt': 't',
            'q': text
        })
        req = urllib.request.Request(f"{url}?{params}", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, timeout=10) as response:
            result = json.loads(response.read().decode('utf-8'))
            return ''.join([item[0] for item in result[0] if item[0]])
    except:
        return None

# ---------------- Core ----------------

def extract_segments(video_id):
    temp = tempfile.mkdtemp()
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"

        ydl_opts = {
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en'],
            'skip_download': True,
            'outtmpl': f"{temp}/%(id)s.%(ext)s",
            'quiet': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android']
                }
            }
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        vtt = [f for f in os.listdir(temp) if f.endswith('.vtt')]
        if not vtt:
            return []

        records = []
        for cap in webvtt.read(os.path.join(temp, vtt[0])):
            txt = clean(cap.text)
            if txt:
                records.append({
                    'start': ts_to_sec(cap.start),
                    'end': ts_to_sec(cap.end),
                    'text': txt
                })

        if not records:
            return []

        # Merge naturally by ~30 second chunks
        segments = []
        current = {
            'start': records[0]['start'],
            'end': records[0]['end'],
            'texts': [records[0]['text']]
        }

        for r in records[1:]:
            duration = r['end'] - current['start']
            pause = r['start'] - current['end']

            # Start new segment if: duration >= WINDOW or big pause
            if duration >= WINDOW or pause > 2.0:
                merged = remove_duplicates(current['texts'])
                if merged:
                    segments.append({
                        'start': current['start'],
                        'end': current['end'],
                        'text': merged
                    })
                current = {
                    'start': r['start'],
                    'end': r['end'],
                    'texts': [r['text']]
                }
            else:
                current['texts'].append(r['text'])
                current['end'] = r['end']

        # Last segment
        if current['texts']:
            merged = remove_duplicates(current['texts'])
            if merged:
                segments.append({
                    'start': current['start'],
                    'end': current['end'],
                    'text': merged
                })

        return segments

    finally:
        shutil.rmtree(temp, ignore_errors=True)

# ---------------- HTTP ----------------

class Handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path != '/transcript':
            self.send_error(404)
            return

        params = parse_qs(parsed.query)
        vid = params.get('v', [None])[0]
        translate = params.get('translate', ['false'])[0] == 'true'

        if not vid:
            self.send_json(400, {'error':'missing v'})
            return

        segments = extract_segments(vid)
        if not segments:
            self.send_json(404, {'error':'no subtitles'})
            return

        # Translate if requested
        if translate:
            print(f"🌐 Translating {len(segments)} segments...")
            for i, seg in enumerate(segments):
                ko = translate_to_korean(seg['text'])
                seg['text_ko'] = ko if ko else seg['text']
                if (i + 1) % 5 == 0:
                    print(f"   {i + 1}/{len(segments)}")
            print("✅ Translation complete")

        self.send_json(200, {'segments': segments})

    def send_json(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Access-Control-Allow-Origin','*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode())

    def log_message(self,*args): pass

# ---------------- Main ----------------

print("🚀 http://localhost:5555")
HTTPServer(('localhost',PORT), Handler).serve_forever()
