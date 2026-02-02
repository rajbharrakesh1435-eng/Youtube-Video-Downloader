from pytubefix import YouTube
import re

def get_video_id(url):
    regex = r"(?:https?:\/\/)?(?:www\.)?(?:youtube\.com\/(?:[^\/\n\s]+\/\S+\/|(?:v|e(?:mbed)?)\/|\S*?[?&]v=)|youtu\.be\/)([a-zA-Z0-9_-]{11})"
    match = re.search(regex, url)
    return match.group(1) if match else None

def get_video_details(url):
    try:
        yt = YouTube(url, use_oauth=False, allow_oauth_cache=True)
        
        streams = []
        # Filter for progressive mp4 streams (video + audio in one file)
        # and one high quality audio-only stream
        
        # 1. All Progressive Video Streams
        prog_streams = yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc()
        
        seen_res = set()
        for s in prog_streams:
            if s.resolution not in seen_res:
                streams.append({
                    "itag": s.itag,
                    "resolution": s.resolution,
                    "type": s.mime_type,
                    "filesize": round(s.filesize / (1024 * 1024), 1)
                })
                seen_res.add(s.resolution)
        
        # 2. Top Audio Stream
        audio_stream = yt.streams.filter(only_audio=True).order_by('abr').desc().first()
        if audio_stream:
            streams.append({
                "itag": audio_stream.itag,
                "resolution": "High Quality Audio",
                "type": "audio/mp3",
                "filesize": round(audio_stream.filesize / (1024 * 1024), 1)
            })

        return {
            "id": yt.video_id,
            "title": yt.title,
            "thumbnail": yt.thumbnail_url,
            "author": yt.author,
            "streams": streams
        }
    except Exception as e:
        print(f"Pytubefix Extraction Error: {e}")
        return None
