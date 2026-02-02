from flask import Flask, request, jsonify, send_from_directory, Response, stream_with_context
from flask_cors import CORS
import yt_service
import requests
import concurrent.futures
from pytubefix import YouTube

import os

# Set base path to the root of the project (one level up from 'backend')
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
frontend_dir = os.path.join(base_dir, 'frontend')

app = Flask(__name__, 
            static_folder=frontend_dir,
            template_folder=frontend_dir)
CORS(app)

# Use a persistent session for connection pooling
session = requests.Session()
session.headers.update({
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Accept': '*/*',
    'Connection': 'keep-alive',
})

@app.route('/')
def home():
    return send_from_directory(frontend_dir, 'index.html')

@app.route('/thumbnails')
def thumbnails():
    return send_from_directory(frontend_dir, 'thumbnails.html')

@app.route('/features')
def features():
    return send_from_directory(frontend_dir, 'features.html')

@app.route('/css/<path:path>')
def send_css(path):
    return send_from_directory(os.path.join(frontend_dir, 'css'), path)

@app.route('/js/<path:path>')
def send_js(path):
    return send_from_directory(os.path.join(frontend_dir, 'js'), path)

@app.route('/api/analyze', methods=['POST'])
def analyze():
    try:
        data = request.json
        if not data or 'url' not in data:
            return jsonify({"error": "No URL provided"}), 400
            
        url = data.get('url')
        print(f"--- Analysis Request: {url} ---")
        
        details = yt_service.get_video_details(url)
        if not details:
            print(f"Error: yt_service returned None for {url}")
            return jsonify({"error": "This video is restricted or unavailable. Try another link."}), 400
            
        # Use a safer print for Windows consoles
        safe_title = details.get('title', 'Unknown').encode('ascii', 'ignore').decode('ascii')
        print(f"Success: Found '{safe_title}' with {len(details.get('streams', []))} streams.")
        return jsonify(details)
        
    except Exception as e:
        print(f"CRITICAL API ERROR: {str(e).encode('ascii', 'ignore').decode('ascii')}")
        import traceback
        traceback.print_exc()
        return jsonify({"error": f"Internal Server Error: {str(e)}"}), 500

@app.route('/api/download')
def download():
    url = request.args.get('url')
    itag = request.args.get('itag')
    
    if not url or not itag:
        return "Missing parameters", 400
        
    try:
        yt = YouTube(url)
        stream = yt.streams.get_by_itag(int(itag))
        media_url = stream.url
        total_size = stream.filesize
        
        filename = "".join([c for c in f"{yt.title}.{'mp3' if stream.type == 'audio' else 'mp4'}" if c.isalnum() or c in (' ', '.', '_', '-')]).strip()
        
        # 2. Optimized Turbo-Speed Segmented Generator
        @stream_with_context
        def generate():
            # Use 32 segments for ultra-fast TTFB (Time To First Byte)
            num_segments = 32
            segment_size = total_size // num_segments
            
            ranges = []
            for i in range(num_segments):
                start = i * segment_size
                end = (i + 1) * segment_size - 1 if i < num_segments - 1 else total_size - 1
                ranges.append((start, end))

            def download_range(r_item):
                start, end = r_item
                try:
                    range_headers = {'Range': f'bytes={start}-{end}'}
                    with session.get(media_url, headers=range_headers, stream=True, timeout=30) as r:
                        r.raise_for_status()
                        return r.content
                except Exception as e:
                    print(f"Segment download error: {e}")
                    return b""

            # Using ThreadPoolExecutor to fetch segments
            with concurrent.futures.ThreadPoolExecutor(max_workers=16) as executor:
                # Submit first couple of segments early to show progress instantly
                futures = [executor.submit(download_range, r) for r in ranges]
                for future in futures:
                    yield future.result()
        
        return Response(
            generate(),
            mimetype=stream.mime_type,
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": total_size,
                "Cache-Control": "no-cache"
            }
        )
    except Exception as e:
        safe_err = str(e).encode('ascii', 'ignore').decode('ascii')
        print(f"Pytubefix Turbo Error: {safe_err}")
        return f"Download failed: {str(e)}", 500

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False, threaded=True)
