import yt_service
import time

url = "https://www.youtube.com/watch?v=kJQP7kiw5Fk"
print(f"Testing analysis for: {url}")
start = time.time()
try:
    details = yt_service.get_video_details(url)
    end = time.time()
    if details:
        print(f"SUCCESS: {details['title']}")
        print(f"Streams found: {len(details['streams'])}")
        print(f"Time taken: {end - start:.2f}s")
    else:
        print("FAILED: No details returned.")
except Exception as e:
    print(f"ERROR: {e}")
